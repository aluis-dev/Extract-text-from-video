from __future__ import annotations

import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4
import re


OUTPUT_DIR = Path("output")
RECORDINGS_DIR = Path("recordings")
RECORDING_STEM_RE = re.compile(r"^grabacion_\d{8}_\d{6}_\d{6}_[a-f0-9]{8}$")


@contextmanager
def temporary_audio_file(audio_bytes: bytes, suffix: str = ".wav"):
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_path = Path(temp_file.name)
    try:
        temp_file.write(audio_bytes)
        temp_file.flush()
        temp_file.close()
        yield temp_path
    finally:
        if temp_path.exists():
            temp_path.unlink()


def build_recording_stem() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return f"grabacion_{timestamp}_{uuid4().hex[:8]}"


def save_recording_audio(audio_bytes: bytes, stem: str | None = None) -> Path:
    RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
    stem = _ensure_safe_stem(stem) if stem else build_recording_stem()
    output_path = RECORDINGS_DIR / f"{stem}.wav"
    output_path.write_bytes(audio_bytes)
    return output_path


def save_transcription(text: str, stem: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"{stem}.txt"
    output_path.write_text(text.strip() + "\n", encoding="utf-8")
    return output_path


def read_transcription(stem: str) -> str | None:
    transcription_path = OUTPUT_DIR / f"{stem}.txt"
    if not transcription_path.exists():
        return None
    return transcription_path.read_text(encoding="utf-8").strip()


def list_recordings() -> list[dict[str, object]]:
    if not RECORDINGS_DIR.exists():
        return []

    recordings: list[dict[str, object]] = []
    for audio_path in RECORDINGS_DIR.glob("*.wav"):
        stem = audio_path.stem
        if not RECORDING_STEM_RE.match(stem):
            continue
        transcription = read_transcription(stem)
        recordings.append(
            {
                "stem": stem,
                "audio_path": audio_path,
                "transcription": transcription,
                "has_transcription": transcription is not None,
            }
        )

    recordings.sort(key=lambda item: str(item["stem"]), reverse=True)
    return recordings


def _ensure_safe_stem(stem: str) -> str:
    if not RECORDING_STEM_RE.match(stem):
        raise ValueError("Nombre de grabación no válido")
    return stem


def _ensure_within_base(path: Path, base_dir: Path) -> None:
    resolved_path = path.resolve()
    resolved_base = base_dir.resolve()
    if resolved_path != resolved_base and resolved_base not in resolved_path.parents:
        raise ValueError("Ruta fuera de la carpeta permitida")


def delete_recording(stem: str) -> None:
    stem = _ensure_safe_stem(stem)
    audio_path = RECORDINGS_DIR / f"{stem}.wav"
    transcription_path = OUTPUT_DIR / f"{stem}.txt"

    for path, base_dir in ((audio_path, RECORDINGS_DIR), (transcription_path, OUTPUT_DIR)):
        _ensure_within_base(path, base_dir)
        if path.exists():
            path.unlink()


def bytes_from_audio_input(audio_input) -> bytes:
    if audio_input is None:
        raise ValueError("No hay audio para guardar")
    if isinstance(audio_input, bytes):
        return audio_input
    if hasattr(audio_input, "getvalue"):
        return audio_input.getvalue()
    if hasattr(audio_input, "read"):
        return audio_input.read()
    raise TypeError("Formato de audio no compatible")
