"""run.py: a folder of call recordings -> one transcript per call.

python run.py calls/                 both STTs (needs SARVAM_API_KEY in .env)
python run.py calls/ --free          only kili, nothing leaves this computer
python run.py one_call.wav --out my_folder

For every call it writes <name>.txt to read and <name>.json with every option, vote and time.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv

from cut import RATE, Call, Vad, cut
from stt import Kili, Sarvam, SttError
from vote import Place, Word, vote
from words import show, words

log = logging.getLogger("run")
SOUND_FILES = {".wav", ".mp3", ".flac", ".ogg", ".opus"}
TRUST = 40                   # when all texts agree on fewer than 40 of 100 words, we say: do not trust this transcript
RUPEES_A_MINUTE = 0.49       # Sarvam's price


def listen(call: Call, kili: Kili, sarvam: Sarvam | None) -> list[list[list[Word]]]:
    """For every long piece: [kili's text from the short pieces, kili's text from the long piece, Sarvam's text from the long piece]"""
    if sarvam:                                                        # ask for all long pieces at once, the answers are saved
        with ThreadPoolExecutor(4) as pool: theirs = list(pool.map(lambda p: sarvam(p.sound, "verbatim"), call.long))
    out = []
    for n, piece in enumerate(call.long):
        short = [Word(w, r) for r in piece.replies for heard, _, _ in kili(call.replies[r].sound) for w in words(heard)]
        long = [Word(w, piece.replies[max(k for k, s in enumerate(piece.starts) if s <= max(0.0, (a + b) / 2) or k == 0)])
                for heard, a, b in kili(piece.sound) for w in words(heard)]
        out.append([short, long] + ([[Word(w) for w in words(theirs[n])]] if sarvam else []))
    return out


def lines_of(call: Call, places: list[list[Place]], bot_texts: list[str]) -> list[dict]:
    """Put the customer's replies and the bot's parts in the order of time. Words we are not sure of go in [ ]."""
    lines = [{"time": p.start, "who": "Bot", "text": " ".join(t.split())} for p, t in zip(call.bot, bot_texts) if t.strip()]
    for piece, found in zip(call.long, places):
        replies: dict[int, list[tuple[str, bool]]] = {}
        now = piece.replies[0]
        for place in found:
            for w in place.words:
                now = max(now, w.reply if w.reply is not None else now)
                replies.setdefault(now, []).append((show(w.text), bool(place.options)))
        for r, said in replies.items():
            text, open_ = "", False
            for w, unsure in said:
                if open_ and not unsure: text, open_ = text + "]", False
                text += (" " if text else "") + ("[" if unsure and not open_ else "") + w
                open_ = unsure
            lines.append({"time": call.replies[r].start, "who": "Customer", "text": text + ("]" if open_ else "")})
    return sorted(lines, key=lambda x: x["time"])


def clock(seconds: float) -> str: return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def one_call(path: Path, out: Path, vad: Vad, kili: Kili, sarvam: Sarvam | None, customer: int) -> dict:
    call = cut(path, vad, customer)
    texts = listen(call, kili, sarvam)
    if sum(len(p.sound) for p in call.long) > 20 * RATE and not any(t[1] for t in texts):
        raise SttError("kili wrote nothing for a whole call, something is wrong with its model file")
    places = [vote(t) for t in texts]
    if sarvam:
        with ThreadPoolExecutor(4) as pool: bot = list(pool.map(lambda p: sarvam(p.sound, "codemix"), call.bot))
    else: bot = [" ".join(w for w, _, _ in kili(p.sound)) for p in call.bot]
    everything = [p for found in places for p in found]
    sure = round(100 * sum(len(p.words) for p in everything if not p.options) / sum(max(1, len(p.words)) for p in everything)) if everything else None
    lines = lines_of(call, places, bot)
    first = [f"[{clock(call.replies[p.reply if p.reply is not None else piece.replies[0]].start)}] {p.risk}: " + " | ".join(show_all(o) or "(nothing)" for o in dict.fromkeys(p.options))
             for piece, found in zip(call.long, places) for p in found if p.risk]
    trust = "The customer says nothing in this call." if sure is None else f"All texts agree on {sure} of 100 words." + (" DO NOT TRUST this transcript without listening." if sure < TRUST else "")
    head = [f"Call: {path.stem}", trust, "[ ] = not sure, the texts differ here", ""]
    body = [f"[{clock(x['time'])}] {x['who']}: {x['text']}" for x in lines]
    tail = ["", "Listen to these first (a number, a day or a yes/no differs):", *first] if first else []
    (out / f"{path.stem}.txt").write_text("\n".join(head + body + tail) + "\n", encoding="utf-8")
    result = {"call": path.stem, "folder": path.parent.name, "seconds": round(call.seconds, 1), "agree": sure, "lines": lines, "places": [[asdict(p) for p in found] for found in places],
              "texts": {name: [" ".join(w.text for w in t[n]) for t in texts] for n, name in enumerate(["kili short", "kili long", "sarvam long"][:2 + bool(sarvam)])}}
    (out / f"{path.stem}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def show_all(text: str) -> str: return " ".join(show(w) for w in text.split())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("calls", type=Path, help="a sound file or a folder")
    ap.add_argument("--out", type=Path, default=Path("transcripts"))
    ap.add_argument("--free", action="store_true", help="use only kili, nothing is sent to an API")
    ap.add_argument("--customer", choices=("left", "right"), default="left", help="the customer's channel")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s", datefmt="%H:%M:%S")
    load_dotenv(Path(__file__).parent / ".env")
    files = [a.calls] if a.calls.is_file() else sorted(f for f in a.calls.rglob("*") if f.suffix.lower() in SOUND_FILES and "__MACOSX" not in f.parts)
    if not files: log.error("no sound files in %s", a.calls); return 1
    sarvam = None if a.free else Sarvam()
    if sarvam and not sarvam.key: log.error("SARVAM_API_KEY is missing in .env. Add it, or run with --free to use only kili."); return 1
    a.out.mkdir(parents=True, exist_ok=True)
    vad, kili, failed = Vad(), Kili(), 0
    for f in files:
        t = time.time()
        try:
            r = one_call(f, a.out, vad, kili, sarvam, 0 if a.customer == "left" else 1)
            log.info("%s: done in %.0f s, all texts agree on %s of 100 words", f.stem, time.time() - t, r["agree"])
        except (SttError, OSError, RuntimeError) as e:
            failed += 1
            log.error("%s: failed, %s", f.stem, e)
    if sarvam: log.info("Sarvam heard %.1f minutes in this run, about %.1f rupees", sarvam.seconds / 60, sarvam.seconds / 60 * RUPEES_A_MINUTE)
    log.info("%d of %d calls done, transcripts are in %s", len(files) - failed, len(files), a.out)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
