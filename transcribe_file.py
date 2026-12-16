from __future__ import annotations

import argparse
import time
from pathlib import Path


OUTPUT_DIR = Path("output")

# Modelos MLX (GPU de Apple Silicon). "turbo" no sabe traducir, así que la
# traducción al inglés usa large-v3 completo.
MLX_MODELS = {
    "large-v3-turbo": "mlx-community/whisper-large-v3-turbo",
    "large-v3": "mlx-community/whisper-large-v3-mlx",
    "medium": "mlx-community/whisper-medium-mlx",
    "small": "mlx-community/whisper-small-mlx",
}
MLX_TRANSLATE_MODEL = "large-v3"


def run_openai(model, audio_path: Path, language: str | None, task: str) -> dict:
    options = {"fp16": False, "task": task, "verbose": False}
    if language is not None:
        options["language"] = language
    return model.transcribe(str(audio_path), **options)


def run_mlx(
    model_name: str, audio_path: Path, language: str | None, task: str, **options
) -> dict:
    import mlx_whisper

    repo = MLX_MODELS.get(model_name, model_name)
    return mlx_whisper.transcribe(
        str(audio_path), path_or_hf_repo=repo, language=language, task=task, **options
    )


def save_text(text: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe un archivo de audio/video con Whisper.")
    parser.add_argument("audio", type=Path, help="Archivo de audio o video (m4a, mp3, mp4, wav...)")
    parser.add_argument(
        "--engine",
        choices=["mlx", "openai"],
        default="mlx",
        help="mlx: GPU de Apple Silicon (rápido, default). openai: openai-whisper en CPU (lento)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Modelo de Whisper (default: large-v3-turbo con mlx, large-v3 con openai)",
    )
    parser.add_argument("--language", default=None, help="Idioma del audio (es, en...). Omitir para autodetectar")
    parser.add_argument("--translate", action="store_true", help="Generar también la traducción al inglés")
    args = parser.parse_args()

    if not args.audio.exists():
        parser.error(f"No existe el archivo: {args.audio}")

    if args.engine == "mlx":
        model_name = args.model or "large-v3-turbo"

        def run(language: str | None, task: str) -> dict:
            name = MLX_TRANSLATE_MODEL if task == "translate" and model_name.endswith("turbo") else model_name
            return run_mlx(name, args.audio, language, task)
    else:
        from transcriber import load_model

        model_name = args.model or "large-v3"
        print(f"Cargando modelo {model_name}...")
        model = load_model(model_name)

        def run(language: str | None, task: str) -> dict:
            return run_openai(model, args.audio, language, task)

    start = time.time()
    print(f"Transcribiendo con {args.engine} / {model_name}...")
    result = run(args.language, "transcribe")
    detected = result.get("language") or args.language or "unknown"
    original_path = save_text(result.get("text") or "", OUTPUT_DIR / f"{args.audio.stem}_{detected}.txt")
    print(f"Idioma: {detected} -> {original_path} ({time.time() - start:.0f}s)")

    if args.translate and detected != "en":
        start = time.time()
        print("Traduciendo al inglés...")
        translated = run(detected, "translate")
        english_path = save_text(translated.get("text") or "", OUTPUT_DIR / f"{args.audio.stem}_en.txt")
        print(f"Traducción -> {english_path} ({time.time() - start:.0f}s)")


if __name__ == "__main__":
    main()
