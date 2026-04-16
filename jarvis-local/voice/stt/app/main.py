import os
import tempfile
from typing import Optional

from fastapi import FastAPI, File, Form, UploadFile
from faster_whisper import WhisperModel

app = FastAPI(title="Jarvis STT", version="0.1.0")

WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "small")
DEVICE = os.environ.get("WHISPER_DEVICE", "cpu")
COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "int8")

_model: Optional[WhisperModel] = None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(WHISPER_MODEL, device=DEVICE, compute_type=COMPUTE_TYPE)
    return _model


@app.get("/health")
async def health():
    return {"status": "ok", "model": WHISPER_MODEL}


@app.post("/transcribe")
async def transcribe(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
):
    # Persist file to disk for faster-whisper
    suffix = os.path.splitext(audio.filename or "")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        data = await audio.read()
        tmp.write(data)
        tmp_path = tmp.name

    model = get_model()
    segments, info = model.transcribe(tmp_path, language=language)
    text = "".join([seg.text for seg in segments]).strip()

    try:
        os.unlink(tmp_path)
    except Exception:
        pass

    return {
        "text": text,
        "language": info.language,
        "language_probability": info.language_probability,
    }

