"""Procesa los audios nuevos de input/ (lo dispara launchd con WatchPaths).

Flujo: escanea input/, salta lo ya listado en processed.txt / failed.txt,
espera a que los archivos terminen de copiarse, los transcribe (turbo, inglés)
y escribe output/<base>_en.txt. Sin traducción ni modelos de lenguaje.
"""
from __future__ import annotations

import fcntl
import json
import logging
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone, time as dtime
from pathlib import Path

from transcribe_file import run_mlx, save_text

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "input"
OUTPUT_DIR = ROOT / "output"
LOG_DIR = ROOT / "logs"
PROCESSED_FILE = ROOT / "processed.txt"
FAILED_FILE = ROOT / "failed.txt"
LOCK_FILE = LOG_DIR / "watch_input.lock"

AUDIO_EXTENSIONS = {".m4a", ".mp3", ".wav", ".aac", ".mp4", ".mov"}

# --- Ajustes fáciles de editar -------------------------------------------
# Ventana (hora local, inclusive, a nivel de minuto) que cuenta como "daily".
DAILY_START = dtime(9, 28)
DAILY_END = dtime(10, 0)

MODEL = "large-v3-turbo"
LANGUAGE = "en"
# Vocabulario para Whisper (nombres del equipo, proyectos...). Se lee de
# initial_prompt.txt (ignorado por git, para no publicar datos privados).
INITIAL_PROMPT_FILE = ROOT / "initial_prompt.txt"
DEFAULT_INITIAL_PROMPT = "Daily standup meeting."
PARAGRAPH_GAP_SECONDS = 1.5

STABLE_WAIT_SECONDS = 3.0   # el tamaño no debe cambiar durante este lapso
MIN_MTIME_AGE_SECONDS = 5.0  # y el mtime debe ser más viejo que esto
FFPROBE = "/opt/homebrew/bin/ffprobe"
# --------------------------------------------------------------------------

log = logging.getLogger("watch_input")


def load_initial_prompt() -> str:
    if INITIAL_PROMPT_FILE.exists():
        text = INITIAL_PROMPT_FILE.read_text(encoding="utf-8").strip()
        if text:
            return text
    return DEFAULT_INITIAL_PROMPT


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_DIR / "watch_input.log", encoding="utf-8")],
    )


def read_names(path: Path) -> set[str]:
    if not path.exists():
        return set()
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            names.add(line.split("\t")[0])
    return names


def append_line(path: Path, line: str) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def list_candidates(input_dir: Path, skip: set[str]) -> list[Path]:
    return sorted(
        p
        for p in input_dir.iterdir()
        if p.is_file()
        and not p.name.startswith(".")
        and p.suffix.lower() in AUDIO_EXTENSIONS
        and p.name not in skip
    )


def wait_until_stable(files: list[Path]) -> list[Path]:
    """Devuelve los archivos que ya no están creciendo."""
    if not files:
        return []
    before = {}
    for p in files:
        try:
            before[p] = p.stat().st_size
        except OSError:
            pass
    time.sleep(STABLE_WAIT_SECONDS)
    stable = []
    now = time.time()
    for p, size in before.items():
        try:
            st = p.stat()
        except OSError:
            continue
        if st.st_size == size and now - st.st_mtime > MIN_MTIME_AGE_SECONDS:
            stable.append(p)
        else:
            log.info("Aún copiándose, se omite por ahora: %s", p.name)
    return stable


def probe_creation_time(path: Path) -> datetime | None:
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "quiet", "-print_format", "json", "-show_entries",
             "format_tags=creation_time", str(path)],
            capture_output=True, text=True, timeout=30, check=True,
        ).stdout
        value = json.loads(out).get("format", {}).get("tags", {}).get("creation_time")
        if not value:
            return None
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone()
    except Exception as exc:  # ffprobe ausente, JSON raro, etc.
        log.warning("ffprobe falló para %s: %s", path.name, exc)
        return None


def recording_start(path: Path) -> datetime:
    """Inicio de la grabación en hora local: creation_time, o st_birthtime."""
    dt = probe_creation_time(path)
    if dt is not None:
        return dt
    st = path.stat()
    return datetime.fromtimestamp(getattr(st, "st_birthtime", st.st_mtime)).astimezone()


def is_daily(start: datetime) -> bool:
    hm = (start.hour, start.minute)
    return (DAILY_START.hour, DAILY_START.minute) <= hm <= (DAILY_END.hour, DAILY_END.minute)


def choose_base(start: datetime, output_dir: Path) -> str:
    date = start.strftime("%Y-%m-%d")
    base = f"{date}_daily" if is_daily(start) else f"{date}_meeting-{start.strftime('%H%M')}"
    candidate, n = base, 1
    while (output_dir / f"{candidate}_{LANGUAGE}.txt").exists():
        n += 1
        candidate = f"{base}-{n}"
    return candidate


def segments_to_text(result: dict) -> str:
    segments = result.get("segments") or []
    if not segments:
        return (result.get("text") or "").strip()
    paragraphs: list[list[str]] = []
    prev_end = None
    for seg in segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        if prev_end is None or seg["start"] - prev_end > PARAGRAPH_GAP_SECONDS:
            paragraphs.append([])
        paragraphs[-1].append(text)
        prev_end = seg["end"]
    return "\n\n".join(" ".join(p) for p in paragraphs)


def transcribe(path: Path) -> dict:
    return run_mlx(
        MODEL, path, LANGUAGE, "transcribe",
        condition_on_previous_text=False,
        word_timestamps=True,
        hallucination_silence_threshold=2.0,
        initial_prompt=load_initial_prompt(),
    )


def notify(title: str, message: str) -> None:
    try:
        script = f'display notification {json.dumps(message)} with title {json.dumps(title)}'
        subprocess.run(["osascript", "-e", script], timeout=10, capture_output=True)
    except Exception as exc:
        log.warning("Notificación falló: %s", exc)


def process_file(path: Path) -> str:
    start = recording_start(path)
    base = choose_base(start, OUTPUT_DIR)
    log.info("Transcribiendo %s -> %s (inicio local %s)", path.name, base, start.isoformat())
    t0 = time.time()
    result = transcribe(path)
    out = save_text(segments_to_text(result), OUTPUT_DIR / f"{base}_{LANGUAGE}.txt")
    append_line(PROCESSED_FILE, f"{path.name}\t{base}")
    log.info("Listo %s en %.0fs -> %s", path.name, time.time() - t0, out)
    return base


def run_pass() -> int:
    """Una pasada; devuelve cuántos candidatos había (0 = nada pendiente)."""
    skip = read_names(PROCESSED_FILE) | read_names(FAILED_FILE)
    candidates = list_candidates(INPUT_DIR, skip)
    files = wait_until_stable(candidates)
    for path in files:
        try:
            base = process_file(path)
            notify("Transcripción lista", f"{path.name} -> {base}_{LANGUAGE}.txt")
        except Exception:
            log.error("Falló %s:\n%s", path.name, traceback.format_exc())
            append_line(FAILED_FILE, path.name)
            notify("Transcripción falló", path.name)
    return len(candidates)  # incluye los aún-no-estables: se reintentan


def main() -> int:
    setup_logging()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    lock = LOCK_FILE.open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log.info("Otra instancia está corriendo; salgo.")
        return 0
    log.info("Inicio de pasada")
    while run_pass():
        pass
    log.info("Nada nuevo; fin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
