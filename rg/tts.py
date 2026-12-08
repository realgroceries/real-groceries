"""Narration engines.

- kokoro: Apache-2.0 open model, free, runs on the GitHub Actions runner (default).
- elevenlabs: human-sounding paid voice. Needs the ELEVENLABS_API_KEY secret and
  RG_VOICE_ENGINE=elevenlabs. Turned on only with John's approval.
- silent: timed silence for fast tests.
"""
from __future__ import annotations

import base64
import io
import json
import re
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

    def __init__(self, msg: str, status: int | None = None):
        super().__init__(msg)
        self.status = status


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
        raise TTSError(f"ElevenLabs HTTP {e.code}: {e.read()[:300]!r}", e.code) from e
    except urllib.error.URLError as e:
        raise TTSError(f"ElevenLabs unreachable: {e}") from e


def current_voice_id(voice_cfg: dict) -> str:
    # config.yaml wins over the repo variable so a voice change ships with a commit (John picked Eryn, Dec 6).
    return voice_cfg.get("elevenlabs_voice_id") or os.environ.get("RG_ELEVENLABS_VOICE_ID") or DEFAULT_ELEVEN_VOICE


def voice_pool(voice_cfg: dict) -> list[str]:
    return [v for v in (voice_cfg.get("elevenlabs_voice_pool") or []) if v]


def pick_voice(voice_cfg: dict, key: str) -> str:
    """Voice for one post: rotate the pool by date and slot ("2026-12-09:A"), so neighbouring Reels differ."""
    pool = voice_pool(voice_cfg)
    if not pool:
        return current_voice_id(voice_cfg)
    import datetime as _dt
    import hashlib as _h
    try:
        d, slot = key.split(":")[:2]
        n = _dt.date.fromisoformat(d).toordinal() * 3 + "ABCW".find(slot[:1]) % 4
    except (ValueError, IndexError):
        n = int(_h.sha1(key.encode()).hexdigest(), 16)
    return pool[n % len(pool)]


_model_ok: dict[str, bool] = {}


def _settings(vc: dict) -> dict:
    # Lower stability and some style = more expressive, less "announcer" delivery.
    return {"stability": float(vc.get("elevenlabs_stability", 0.35)), "similarity_boost": 0.8,
            "style": float(vc.get("elevenlabs_style", 0.35)), "speed": float(vc.get("elevenlabs_speed", 1.0)),
            "use_speaker_boost": True}


TAG_MODELS = {"eleven_v3", "eleven_v4"}  # models that take inline delivery tags like [casual]
DELIVERY_TAG = "[conversational] "  # John, Dec 6: the voice sounded too AI; a conversational read sounds human


def _models(vc: dict) -> list[str]:
    first = os.environ.get("RG_ELEVENLABS_MODEL") or vc.get("elevenlabs_model") or "eleven_v4"
    return [first] + [m for m in ("eleven_multilingual_v2",) if m != first]


def _eleven_tts(path: str, body: dict, vc: dict) -> tuple[bytes, str]:
    """Try the preferred model, then fall back to multilingual v2 if the API rejects it."""
    models = [m for m in _models(vc) if _model_ok.get(m) is not False]
    for i, m in enumerate(models):
        try:
            send = dict(body, model_id=m)
            if m not in TAG_MODELS and "text" in send:  # older models would read [tags] out loud
                send["text"] = re.sub(r"\[[^\]]*\]\s*", "", send["text"])
            out = _eleven_request(path, send)
            _model_ok[m] = True
            return out, m
        except TTSError as e:
            if e.status in (400, 404, 422) and i < len(models) - 1 and "api_key" not in str(e):
                _model_ok[m] = False
                continue
            raise
    raise TTSError("no ElevenLabs model available")


def _read_wav(raw: bytes) -> np.ndarray:
    import soundfile as sf
    try:
        audio, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
    except Exception as e:  # noqa: BLE001
        raise TTSError(f"ElevenLabs returned unreadable audio: {e}") from e
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != SR:
        raise TTSError(f"ElevenLabs returned {sr} Hz, expected {SR}")
    return audio.astype(np.float32)


def _elevenlabs(text: str, voice_cfg: dict, prev: str | None, nxt: str | None) -> np.ndarray:
    body = {"text": text, "voice_settings": _settings(voice_cfg)}
    if prev:
        body["previous_text"] = prev
    if nxt:
        body["next_text"] = nxt
    raw, _ = _eleven_tts(f"/v1/text-to-speech/{current_voice_id(voice_cfg)}?output_format=wav_24000", body, voice_cfg)
    return _read_wav(raw)


def speak_script(says: list[str], voice_cfg: dict) -> tuple[np.ndarray, list[float], str]:
    """Read the whole script in one take (natural flow between lines) and return
    the audio, each line's start time from ElevenLabs' character timestamps, and the model used."""
    audio, starts, model, _ = speak_script_words(says, voice_cfg)
    return audio, starts, model


def speak_script_words(says: list[str], voice_cfg: dict):
    """Like speak_script, plus word timings [(start, end, word), ...] for synced captions."""
    parts = [s.strip() for s in says]
    text, offsets = "", []
    for p in parts:
        offsets.append(len(text))
        text += p + " "
    text = text.rstrip()
    tag = voice_cfg.get("elevenlabs_delivery_tag", DELIVERY_TAG) if _models(voice_cfg)[0] in TAG_MODELS else ""
    if tag:
        text = tag + text
        offsets = [o + len(tag) for o in offsets]
    raw, model = _eleven_tts(f"/v1/text-to-speech/{current_voice_id(voice_cfg)}/with-timestamps"
                             "?output_format=wav_24000", {"text": text, "voice_settings": _settings(voice_cfg)},
                             voice_cfg)
    data = json.loads(raw)
    audio = _read_wav(base64.b64decode(data["audio_base64"]))
    total = len(audio) / SR
    al = data.get("alignment") or {}
    starts_c = al.get("character_start_times_seconds") or []
    ends_c = al.get("character_end_times_seconds") or []
    if tag and model not in TAG_MODELS:  # fell back to a model that got the text without the tag
        text = text[len(tag):]
        offsets = [o - len(tag) for o in offsets]
    aligned = len(starts_c) == len(text)
    if aligned:
        starts = [float(starts_c[min(o, len(text) - 1)]) for o in offsets]
    else:  # no usable alignment: split by text length
        starts = [total * o / max(len(text), 1) for o in offsets]
    starts[0] = 0.0
    words = []
    for m in re.finditer(r"\S+", text):
        if re.fullmatch(r"\[[^\]]*\]", m.group()):  # delivery tags aren't spoken, so no caption
            continue
        a, b = m.start(), m.end() - 1
        if aligned:
            ws = float(starts_c[a])
            we = float(ends_c[b]) if len(ends_c) == len(text) else float(starts_c[min(b + 1, len(text) - 1)])
        else:
            ws, we = total * a / max(len(text), 1), total * (b + 1) / max(len(text), 1)
        words.append((ws, max(we, ws + 0.05), m.group()))
    return audio, starts, model, words


def shared_voices(limit: int = 4) -> list[dict]:
    """Conversational American voices from the ElevenLabs voice library, 2 female + 2 male when possible."""
    base = "/v1/shared-voices?page_size=60&language=en&accent=american"
    found: list[dict] = []
    for q in ("&use_cases=social_media&sort=trending", "&use_cases=social_media", "&descriptives=casual", ""):
        try:
            found = json.loads(_eleven_request(base + q, method="GET")).get("voices", [])
        except TTSError as e:
            print("voice library query failed:", q or "(no filter)", e)
            continue
        print(f"voice library {q or '(no filter)'}: {len(found)} voices"
              + (f"; fields {sorted(found[0])[:12]}" if found else ""))
        if len(found) >= limit:
            break
    picks, by_gender = [], {}
    for v in found:
        g = (v.get("gender") or "?").lower()
        if by_gender.get(g, 0) < (limit + 1) // 2 and v.get("public_owner_id") and v.get("voice_id"):
            picks.append(v)
            by_gender[g] = by_gender.get(g, 0) + 1
        if len(picks) == limit:
            break
    return picks


def add_shared_voice(v: dict) -> str:
    """Add a library voice to the account (needed before using it) and return its id."""
    name = (v.get("name") or "library voice")[:40]
    data = json.loads(_eleven_request(f"/v1/voices/add/{v['public_owner_id']}/{v['voice_id']}", {"new_name": name}))
    return data.get("voice_id") or v["voice_id"]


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
