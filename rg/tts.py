"""Narration. Default engine is Kokoro (Apache-2.0 open model, free, runs on the
GitHub Actions runner). 'silent' produces timed silence for fast tests."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

SR = 24000
MODEL_DIR = Path(os.environ.get("RG_TTS_MODEL_DIR", Path.home() / ".cache" / "rg-kokoro"))
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_FILES = ["kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]

_engine = None


def _kokoro():
    global _engine
    if _engine is None:
        from kokoro_onnx import Kokoro
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        for f in MODEL_FILES:
            if not (MODEL_DIR / f).exists():
                import urllib.request
                urllib.request.urlretrieve(MODEL_URL + f, MODEL_DIR / f)
        _engine = Kokoro(str(MODEL_DIR / MODEL_FILES[0]), str(MODEL_DIR / MODEL_FILES[1]))
    return _engine


def speak(text: str, voice_cfg: dict, engine: str | None = None) -> np.ndarray:
    engine = engine or voice_cfg.get("engine", "kokoro")
    if engine == "silent":
        secs = max(1.0, len(text.split()) / 2.7)
        return np.zeros(int(SR * secs), dtype=np.float32)
    if engine == "kokoro":
        samples, sr = _kokoro().create(text, voice=voice_cfg.get("voice", "af_heart"),
                                       speed=float(voice_cfg.get("speed", 1.0)), lang="en-us")
        if sr != SR:
            raise RuntimeError(f"unexpected sample rate {sr}")
        return samples.astype(np.float32)
    raise ValueError(f"TTS engine '{engine}' is not enabled; paid engines need John's approval")
