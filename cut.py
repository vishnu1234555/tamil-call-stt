"""cut.py: one call recording -> the pieces of sound that the STTs will hear.

1. Take the two sides apart. The customer is on the left channel, the bot on the right.
2. Find where the customer talks, with Silero VAD. Every reply is one short piece.
3. Join the replies up to 25 seconds, with half a second of silence between them. These are the long pieces.
4. The bot's side is almost silent between words, so its loudness is enough to cut it.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
import onnxruntime
import soundfile
from scipy.signal import resample_poly

log = logging.getLogger(__name__)

RATE = 16000                 # samples in one second, both STTs want this
STEP = 512                   # Silero looks at 512 samples (32 ms) at a time
SPEECH = 0.5                 # Silero's answer is 0 to 1: how sure it is that somebody talks
SHORTEST = 0.1               # seconds. A shorter sound is not a reply
PAUSE = 0.4                  # seconds of silence that end a reply
EXTRA = 0.2                  # seconds added before and after a reply
LONG = 25                    # seconds in one long piece (Sarvam takes 30 at most)
GAP = 0.5                    # seconds of silence between two replies in a long piece


@dataclass
class Piece:
    start: float             # seconds from the start of the call
    end: float
    sound: np.ndarray


@dataclass
class LongPiece:
    replies: list[int]       # the numbers of the replies inside
    starts: list[float]      # where each reply begins inside this piece, in seconds
    sound: np.ndarray


@dataclass
class Call:
    seconds: float
    replies: list[Piece]     # the customer, short pieces
    long: list[LongPiece]    # the customer, long pieces
    bot: list[Piece]


class Vad:
    """Silero VAD without PyTorch. Gives one number for every 32 ms: how sure it is that somebody talks."""

    def __init__(self) -> None:
        one = onnxruntime.SessionOptions()
        one.intra_op_num_threads = one.inter_op_num_threads = 1
        self.model = onnxruntime.InferenceSession(str(Path(__file__).parent / "models" / "silero_vad.onnx"), one, providers=["CPUExecutionProvider"])

    def __call__(self, sound: np.ndarray) -> list[float]:
        x = np.pad(sound.astype(np.float32) / 32768, (0, -len(sound) % STEP))
        memory, before, sure = np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32), []
        for i in range(0, len(x), STEP):
            now = x[None, i:i + STEP]
            answer, memory = self.model.run(None, {"input": np.concatenate([before, now], 1), "state": memory, "sr": np.array(RATE)})
            before = now[:, -64:]
            sure.append(float(answer[0, 0]))
        return sure


def read_sides(path: Path, customer: int = 0) -> tuple[np.ndarray, np.ndarray | None]:
    """The sound file -> (customer's side, bot's side). A file with one channel has no bot side."""
    sound, rate = soundfile.read(path, dtype="float32", always_2d=True)   # -1 to 1, the same for every kind of file
    if rate != RATE:
        d = gcd(rate, RATE)
        sound = resample_poly(sound, RATE // d, rate // d)
    sound = np.clip(np.round(sound * 32768), -32768, 32767).astype(np.int16)
    if sound.shape[1] == 1:
        log.warning("%s has only one channel. Both voices are mixed, so the text will be mixed too.", path.name)
        return sound[:, 0], None
    return sound[:, customer], sound[:, 1 - customer]


def find_replies(sure: list[float], length: int) -> list[tuple[float, float]]:
    """Silero's numbers -> [(start, end)] of every reply, in seconds.

    A reply starts when Silero is sure (0.5). It ends when Silero hears nobody (under 0.35) for 0.4 seconds."""
    found: list[list[int]] = []
    start = quiet = None                                              # where the reply began, where the silence began
    for i, p in enumerate(sure):
        now = i * STEP
        if p >= SPEECH:
            quiet = None
            if start is None: start = now
        elif p < SPEECH - 0.15 and start is not None:
            if quiet is None: quiet = now
            if now - quiet >= PAUSE * RATE:
                if quiet - start > SHORTEST * RATE: found.append([start, quiet])
                start = quiet = None
    if start is not None and length - start > SHORTEST * RATE: found.append([start, length])

    extra = int(EXTRA * RATE)                                         # 0.2 s more on both sides, or half of the gap if it is small
    for n, reply in enumerate(found):
        if n == 0: reply[0] = max(0, reply[0] - extra)
        if n == len(found) - 1: reply[1] = min(length, reply[1] + extra); break
        gap = found[n + 1][0] - reply[1]
        reply[1] += min(extra, gap // 2)
        found[n + 1][0] -= min(extra, gap // 2)

    seconds = [(a / RATE, b / RATE) for a, b in found]
    return [(round(a, 2), round(b, 2)) for s, e in seconds for a, b in split_long(s, e, sure)]


def split_long(start: float, end: float, sure: list[float]) -> list[tuple[float, float]]:
    """A reply over 25 seconds is cut where Silero is least sure that somebody talks."""
    parts, tick = [], STEP / RATE
    while end - start > LONG:
        a, b = int((start + LONG / 2) / tick), int((start + LONG) / tick)
        cut = (a + int(np.argmin(sure[a:b]))) * tick
        parts.append((start, cut))
        start = cut
    return [*parts, (start, end)]


def join(replies: list[Piece]) -> list[LongPiece]:
    """Put the replies one after another, up to 25 seconds, with half a second of silence after each."""
    groups, seconds = [[]], 0.0
    for n, r in enumerate(replies):
        size = r.end - r.start + GAP
        if groups[-1] and seconds + size > LONG: groups.append([]); seconds = 0.0
        groups[-1].append(n)
        seconds += size
    silence, out = np.zeros(int(GAP * RATE), np.int16), []
    for group in filter(None, groups):
        sounds, starts, at = [], [], 0
        for n in group:
            starts.append(at / RATE)
            sounds += [replies[n].sound, silence]
            at += len(replies[n].sound) + len(silence)
        out.append(LongPiece(group, starts, np.concatenate(sounds)))
    return out


def find_bot(side: np.ndarray) -> list[tuple[float, float]]:
    """[(start, end)] of the bot's speech, in seconds. A pause of 0.7 s starts a new part, 27 s is the longest."""
    step = int(0.02 * RATE)
    loud = np.abs(side[:len(side) // step * step].astype(np.int32)).reshape(-1, step).max(1) > 200
    parts: list[list[float]] = []
    for i in np.flatnonzero(loud):
        t = i * 0.02
        if parts and t - parts[-1][1] < 0.7 and t - parts[-1][0] < 27: parts[-1][1] = t + 0.02
        else: parts.append([t, t + 0.02])
    return [(max(0, a - 0.1), b + 0.15) for a, b in parts if b - a > 0.15]


def cut(path: Path, vad: Vad, customer: int = 0) -> Call:
    """The whole job for one call."""
    mine, bot = read_sides(path, customer)

    def pieces(side: np.ndarray, times: list[tuple[float, float]]) -> list[Piece]:
        return [Piece(s, e, side[int(s * RATE):int(e * RATE)]) for s, e in times]

    replies = pieces(mine, find_replies(vad(mine), len(mine)))
    call = Call(len(mine) / RATE, replies, join(replies), pieces(bot, find_bot(bot)) if bot is not None else [])
    log.info("%s: %.0f s, %d replies, %d long pieces, %d bot parts", path.name, call.seconds, len(call.replies), len(call.long), len(call.bot))
    return call
