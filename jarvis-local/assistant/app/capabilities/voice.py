import base64
import os
import tempfile
from typing import Any, Dict

import httpx

from .registry import CapabilitySpec


VOICE_TRANSCRIBE_SPEC = CapabilitySpec(
    name="voice.transcribe",
    description="Transcribe audio locally via STT service.",
    schema={"audio_wav_base64": "str", "language": "str?"},
)

VOICE_SPEAK_SPEC = CapabilitySpec(
    name="voice.speak",
    description="Synthesize speech locally via TTS service.",
    schema={"text": "str"},
)


STT_URL = os.environ.get("STT_URL", "http://stt:9001")
TTS_URL = os.environ.get("TTS_URL", "http://tts:9002")
VOICE_DEFAULT_LANGUAGE = os.environ.get("VOICE_DEFAULT_LANGUAGE", "pt")


def voice_transcribe(sqlite_path: str, args: Dict[str, Any]) -> Dict[str, Any]:
    _ = sqlite_path
    wav_b64 = str(args["audio_wav_base64"])
    language = args.get("language") or VOICE_DEFAULT_LANGUAGE
    audio_bytes = base64.b64decode(wav_b64.encode("ascii"))

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        with open(tmp_path, "rb") as f:
            files = {"audio": ("audio.wav", f, "audio/wav")}
            data = {"language": language} if language else {}
            r = httpx.post(f"{STT_URL}/transcribe", files=files, data=data, timeout=180)
        r.raise_for_status()
        return r.json()
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def voice_speak(sqlite_path: str, args: Dict[str, Any]) -> Dict[str, Any]:
    _ = sqlite_path
    text = str(args["text"])
    r = httpx.post(f"{TTS_URL}/speak", json={"text": text}, timeout=180)
    r.raise_for_status()
    return r.json()

