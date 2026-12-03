"""Narration engines.

- kokoro: Apache-2.0 open model, free, runs on the GitHub Actions runner (default).
- elevenlabs: human-sounding paid voice. Needs the ELEVENLABS_API_KEY secret and
  RG_VOICE_ENGINE=elevenlabs. Turned on only with John's approval.
- silent: timed silence for fast tests.
"""
from __future__ import annotations

import io
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

SR = 24000
MODEL_DIR = Path(os.environ.get("RG_TTS_MODEL_DIR", Path.home() / ".cache" / "rg-kokoro"))
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_FILES = ["kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]

ELEVEN_API = "https://api.elevenlabs.io"
DEFAULT_ELEVEN_VOICE = "JBFqnCBsd6RMkjVDRZzb"  # example voice from ElevenLabs docs; pick one with `voices`
PAID_ENGINES = {"elevenlabs"}

_engine = None


class TTSError(RuntimeError):
    """The chosen engine could not produce audio (missing key, quota, outage)."""


def resolve_engine(voice_cfg: dict, override: str | None = None) -> str:
    return override or os.environ.get("RG_VOICE_ENGINE") or voice_cfg.get("engine", "kokoro")


def _eleven_request(path: str, body: dict | None = None, method: str = "POST") -> bytes:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise TTSError("ELEVENLABS_API_KEY secret is not set")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(ELEVEN_API + path, data=data, method=method, headers={
        "xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise TTSError(f"ElevenLabs HTTP {e.code}: {e.read()[:300]!r}") from e
    except urllib.error.URLError as e:
        raise TTSError(f"ElevenLabs unreachable: {e}") from e


def current_voice_id(voice_cfg: dict) -> str:
    return os.environ.get("RG_ELEVENLABS_VOICE_ID") or voice_cfg.get("elevenlabs_voice_id") or DEFAULT_ELEVEN_VOICE


def _elevenlabs(text: str, voice_cfg: dict, prev: str | None, nxt: str | None) -> np.ndarray:
    import soundfile as sf
    vid = current_voice_id(voice_cfg)
    body = {
        "text": text,
        "model_id": voice_cfg.get("elevenlabs_model", "eleven_multilingual_v2"),
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.75, "style": 0.2,
                           "speed": float(voice_cfg.get("elevenlabs_speed", 1.05)), "use_speaker_boost": True},
    }
    if prev:
        body["previous_text"] = prev
    if nxt:
        body["next_text"] = nxt
    raw = _eleven_request(f"/v1/text-to-speech/{vid}?output_format=wav_24000", body)
    try:
        audio, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
    except Exception as e:  # noqa: BLE001
        raise TTSError(f"ElevenLabs returned unreadable audio: {e}") from e
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != SR:
        raise TTSError(f"ElevenLabs returned {sr} Hz, expected {SR}")
    return audio.astype(np.float32)


def list_eleven_voices() -> list[dict]:
    data = json.loads(_eleven_request("/v2/voices?page_size=100", method="GET"))
    return [{"voice_id": v["voice_id"], "name": v.get("name"), "category": v.get("category"),
             "labels": v.get("labels"), "preview_url": v.get("preview_url")} for v in data.get("voices", [])]


def compose_music(prompt: str, seconds: int) -> bytes:
    """Instrumental bed from ElevenLabs Music (returns mp3 bytes)."""
    return _eleven_request("/v1/music", {"prompt": prompt, "music_length_ms": int(seconds * 1000),
                                         "model_id": "music_v2_5", "force_instrumental": True})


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


def speak(text: str, voice_cfg: dict, engine: str | None = None,
          prev: str | None = None, nxt: str | None = None) -> np.ndarray:
    engine = resolve_engine(voice_cfg, engine)
    if engine == "silent":
        secs = max(1.0, len(text.split()) / 2.7)
        return np.zeros(int(SR * secs), dtype=np.float32)
    if engine == "kokoro":
        samples, sr = _kokoro().create(text, voice=voice_cfg.get("voice", "af_heart"),
                                       speed=float(voice_cfg.get("speed", 1.0)), lang="en-us")
        if sr != SR:
            raise RuntimeError(f"unexpected sample rate {sr}")
        return samples.astype(np.float32)
    if engine == "elevenlabs":
        return _elevenlabs(text, voice_cfg, prev, nxt)
    raise ValueError(f"unknown TTS engine '{engine}'")
