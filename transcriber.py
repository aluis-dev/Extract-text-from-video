from __future__ import annotations

import importlib
from pathlib import Path


def load_model(model_name: str):
    whisper = importlib.import_module("whisper")
    return whisper.load_model(model_name)


def transcribe_audio(model, audio_path: str | Path, language: str = "es") -> str:
    result = model.transcribe(str(audio_path), fp16=False, language=language)
    return (result.get("text") or "").strip()
