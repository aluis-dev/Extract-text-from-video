# Transcriptor de Videos con Whisper

Este script permite transcribir múltiples archivos de video a texto utilizando el modelo Whisper de OpenAI. El script extrae el audio de los videos y genera archivos de texto con las transcripciones.

## 🚀 Características

- Transcripción de múltiples videos en secuencia
- Soporte para diferentes modelos de Whisper (tiny, base, small, medium, large)
- Extracción automática de audio usando FFmpeg
- Limpieza automática de archivos temporales
- Manejo de errores robusto
- Optimizado para transcripción en español

## 📋 Requisitos Previos

1. Python 3.7 o superior
2. FFmpeg instalado en el sistema
3. Las siguientes bibliotecas de Python:
   ```bash
   pip install openai-whisper
   pip install ffmpeg-python
   ```

## 🛠️ Instalación

1. Clone o descargue este repositorio
2. Instale las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Asegúrese de tener FFmpeg instalado:
   - En macOS (usando Homebrew):
     ```bash
     brew install ffmpeg
     ```
   - En Ubuntu/Debian:
     ```bash
     sudo apt update && sudo apt install ffmpeg
     ```

## 📖 Uso

El script se ejecuta desde la línea de comandos con la siguiente sintaxis:

```bash
python app.py video1.mp4 video2.mp4 [--model modelo]
```

### Argumentos

- `videos`: Uno o más archivos de video para transcribir
- `--model`: (Opcional) El modelo de Whisper a utilizar (por defecto: "small")
  - Opciones: tiny, base, small, medium, large
  - A mayor tamaño del modelo, mejor calidad pero más lento

### Ejemplos

1. Transcribir un solo video usando el modelo pequeño (default):
   ```bash
   python app.py video.mp4
   ```

2. Transcribir múltiples videos usando el modelo base:
   ```bash
   python app.py video1.mp4 video2.mp4 video3.mp4 --model base
   ```

3. Transcribir usando el modelo grande para mayor precisión:
   ```bash
   python app.py conferencia.mp4 --model large
   ```

## 📤 Salida

Por cada video procesado, el script:
1. Extrae el audio a un archivo MP3 temporal
2. Transcribe el audio usando Whisper
3. Guarda la transcripción en un archivo .txt con el mismo nombre que el video
4. Elimina el archivo de audio temporal

## ⚡ Rendimiento

- El tiempo de procesamiento depende del:
  - Tamaño del video
  - Modelo de Whisper seleccionado
  - Capacidad de procesamiento de su computadora
- Los modelos más grandes son más precisos pero más lentos
- Recomendación para empezar: usar el modelo "small"

## ❗ Solución de Problemas

Si encuentra errores:
1. Verifique que FFmpeg está instalado correctamente
2. Asegúrese de que los videos tienen una pista de audio válida
3. Intente con un modelo más pequeño si hay problemas de memoria
4. Verifique que tiene suficiente espacio en disco

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - vea el archivo LICENSE.md para más detalles
