import base64
import os
import subprocess
import tempfile
from typing import Optional

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Jarvis TTS", version="0.1.0")

PIPER_MODEL = os.environ.get("PIPER_MODEL", "")
PIPER_CONFIG = os.environ.get("PIPER_CONFIG", "")
DEFAULT_VOICE = os.environ.get("TTS_VOICE", "default")
TTS_ENGINE = os.environ.get("TTS_ENGINE", "espeak-ng")  # espeak-ng | piper (optional)

_piper_voice = None


class SpeakRequest(BaseModel):
    text: str
    voice: Optional[str] = None


def _get_piper_voice():
    global _piper_voice
    if _piper_voice is None:
        if not PIPER_MODEL:
            raise RuntimeError("PIPER_MODEL não definido. Configure env para usar piper.")
        from piper import PiperVoice  # import lazy (dependency optional)

        _piper_voice = PiperVoice.load(PIPER_MODEL, config_path=PIPER_CONFIG or None)
    return _piper_voice


@app.get("/health")
async def health():
    engine = "piper" if (TTS_ENGINE == "piper" and PIPER_MODEL) else "espeak-ng"
    return {"status": "ok", "engine": engine, "voice": DEFAULT_VOICE}


@app.post("/speak")
async def speak(req: SpeakRequest):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        out_path = tmp.name

    engine = "piper" if (TTS_ENGINE == "piper" and PIPER_MODEL) else "espeak-ng"
    if engine == "piper":
        voice = _get_piper_voice()
        voice.synthesize(req.text, out_path)
    else:
        # espeak-ng output wav (local, lightweight)
        # voice selection can be done via req.voice if needed (e.g., "pt" or "pt-br")
        voice = (req.voice or DEFAULT_VOICE or "pt").strip()
        # espeak-ng uses -v for voice/language; -w for wav file.
        subprocess.run(["espeak-ng", "-v", voice, "-w", out_path, req.text], check=True)

    with open(out_path, "rb") as f:
        wav_b64 = base64.b64encode(f.read()).decode("ascii")
    try:
        os.unlink(out_path)
    except Exception:
        pass
    return {"audio_wav_base64": wav_b64}

