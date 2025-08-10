import whisper
import ffmpeg
import argparse  # <-- Para leer parámetros de la terminal
from pathlib import Path  # <-- Para manejar rutas de archivos de forma moderna

def transcribe_video(video_path_str: str, model):
    """
    Extrae el audio de un video, lo transcribe y guarda el resultado.
    """
    print(f"--- Iniciando procesamiento para: {video_path_str} ---")
    
    video_path = Path(video_path_str)
    
    # 1. Verificar si el archivo de video existe
    if not video_path.is_file():
        print(f"❌ Error: El archivo '{video_path_str}' no fue encontrado.")
        return # Salta al siguiente video

    # 2. Definir nombres para los archivos de salida
    # El archivo de audio y de texto tendrán el mismo nombre que el video, pero con otra extensión.
    audio_output_path = video_path.with_suffix(".mp3")
    transcription_output_path = video_path.with_suffix(".txt")

    # 3. Extraer el audio del video
    print(f"🔊 Extrayendo audio...")
    try:
        (
            ffmpeg
            .input(str(video_path))
            .output(str(audio_output_path), acodec='libmp3lame')
            .run(overwrite_output=True, quiet=True) # quiet=True para no saturar la consola
        )
        print(f"👍 Audio guardado en: {audio_output_path}")
    except ffmpeg.Error as e:
        print(f"❌ Error al extraer el audio de '{video_path_str}':")
        print(e.stderr.decode())
        return

    # 4. Transcribir el audio extraído
    print("✍️  Transcribiendo audio... (esto puede tardar)")
    try:
        result = model.transcribe(str(audio_output_path), fp16=False) # fp16=False para mayor compatibilidad
        
        # 5. Guardar la transcripción
        with open(transcription_output_path, "w", encoding="utf-8") as file:
            file.write(result["text"])
        print(f"✅ Transcripción guardada en: {transcription_output_path}")

    except Exception as e:
        print(f"❌ Error durante la transcripción: {e}")
    finally:
        # 6. (Opcional) Limpiar el archivo de audio temporal
        audio_output_path.unlink()
        print(f"🗑️  Archivo de audio temporal eliminado: {audio_output_path}")


if __name__ == "__main__":
    # --- Configuración de Argumentos de la Terminal ---
    parser = argparse.ArgumentParser(description="Transcribe múltiples archivos de video usando OpenAI Whisper.")
    parser.add_argument("videos", nargs="+", help="La ruta a uno o más archivos de video para transcribir.")
    parser.add_argument("--model", default="small", help="El modelo de Whisper a utilizar (e.g., tiny, base, small, medium, large).")
    
    args = parser.parse_args()

    # --- Cargar el modelo de Whisper (una sola vez) ---
    print(f"🧠 Cargando el modelo Whisper '{args.model}'... (esto puede tardar la primera vez)")
    try:
        whisper_model = whisper.load_model(args.model)
    except Exception as e:
        print(f"❌ No se pudo cargar el modelo Whisper: {e}")
        exit()
    
    # --- Procesar cada video en un bucle ---
    for video_file in args.videos:
        transcribe_video(video_file, whisper_model)
        print("\n") # Añadir un espacio para legibilidad entre archivos

    print("✨ ¡Todos los videos han sido procesados! ✨")