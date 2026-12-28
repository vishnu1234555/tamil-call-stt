"""stt.py: sound -> text, with two STTs.

kili    free. Runs on this computer, no graphics card needed. The first run downloads 2.4 GB.
Sarvam  paid API. Needs SARVAM_API_KEY in the .env file.

Every answer is saved in cache/. A second run of the same call is quick and costs nothing.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import time
from pathlib import Path
from typing import Callable

import numpy as np
import requests
import soundfile

from cut import RATE

log = logging.getLogger(__name__)
CACHE = Path(__file__).parent / "cache"


class SttError(Exception):
    """A problem that trying again cannot fix, like a wrong key or no credits."""


def saved(name: str, sound: np.ndarray, make: Callable[[], object]) -> object:
    """Give the saved answer for this exact sound, or make it and save it."""
    file = CACHE / f"{name}-{hashlib.sha1(sound.tobytes()).hexdigest()[:20]}.json"
    if file.exists(): return json.loads(file.read_text(encoding="utf-8"))
    answer = make()
    CACHE.mkdir(exist_ok=True)
    file.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
    return answer


class Kili:
    """github.com/shrirajh/parakeet-tamil-kili: NVIDIA's Parakeet, trained further on spoken Tamil."""

    def __init__(self) -> None:
        self.model = None

    def load(self) -> None:
        from huggingface_hub import snapshot_download
        from kili.infer.onnx_run import OnnxASR
        folder = snapshot_download("shrirajh/parakeet-tamil-kili", allow_patterns=["onnx/encoder.onnx*", "onnx/*.npz", "onnx/meta.json"])
        # Its small int8 file wrote empty text on an older CPU, with no error. So we use the full file (fp32).
        self.model = OnnxASR(f"{folder}/onnx", precision="fp32")

    def __call__(self, sound: np.ndarray) -> list[tuple[str, float, float]]:
        """[(word, start, end)], the times are seconds inside this piece"""
        def ask() -> list[tuple[str, float, float]]:
            if self.model is None: self.load()
            return self.model.transcribe_words(sound.astype(np.float32) / 32768)[1]
        return [tuple(w) for w in saved("kili", sound, ask)]


class Sarvam:
    """Sarvam's saaras:v4. verbatim = every word as it was said, codemix = English words in English letters."""

    URL = "https://api.sarvam.ai/speech-to-text"
    BUSY = (429, 500, 502, 503, 504)

    def __init__(self) -> None:
        self.key = os.environ.get("SARVAM_API_KEY", "")
        self.seconds = 0.0                                            # sound sent in this run, to know the cost

    def __call__(self, sound: np.ndarray, mode: str) -> str:
        return saved(f"sarvam-{mode}", sound, lambda: self.ask(sound, mode))

    def ask(self, sound: np.ndarray, mode: str) -> str:
        wav = io.BytesIO()
        soundfile.write(wav, sound, RATE, format="WAV", subtype="PCM_16")
        for wait in (2, 5, 10, 20, 40, None):
            try:
                r = requests.post(self.URL, headers={"api-subscription-key": self.key}, timeout=60, files={"file": ("piece.wav", wav.getvalue(), "audio/wav")},
                                  data={"model": "saaras:v4", "mode": mode, "language_code": "ta-IN"})
                if r.ok:
                    self.seconds += len(sound) / RATE
                    return r.json().get("transcript") or ""
                if r.status_code not in self.BUSY: raise SttError(f"Sarvam said {r.status_code}: {r.text[:300]}")
                problem = f"Sarvam is busy ({r.status_code})"
            except requests.RequestException as e:
                problem = f"no answer from Sarvam ({type(e).__name__})"
            if wait is None: raise SttError(f"{problem}, gave up after 6 tries")
            log.info("%s, trying again in %d s", problem, wait)
            time.sleep(wait)
        raise SttError("Sarvam gave no answer")
