# Transcriptor local con Whisper

Herramientas locales para transcribir audio con Whisper en macOS (Apple Silicon). Todo se procesa en tu máquina.

Hay tres formas de usarlo:

| Forma | Para qué | Motor |
|---|---|---|
| Carpeta `input/` | Dailies y juntas: pegas el audio y se transcribe solo | `mlx-whisper` (GPU), `large-v3-turbo` |
| `transcribe_file.py` | Transcribir un archivo a mano desde la terminal | `mlx-whisper` (default) u `openai-whisper` |
| `app.py` (Streamlit) | Grabar desde el micrófono del navegador y transcribir | `openai-whisper` (CPU) |

## Requisitos

- macOS con Apple Silicon (para `mlx-whisper`)
- Python 3.12 (`numba` no soporta 3.14)
- FFmpeg

## Instalación

```bash
brew install ffmpeg python@3.12
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

La primera transcripción con `mlx-whisper` descarga el modelo de Hugging Face (~1.5 GB para turbo) y lo deja en `~/.cache/huggingface/`. Después funciona sin descargar nada.

## Carpeta `input/` (transcripción automática)

Pega un audio o video (`m4a`, `mp3`, `wav`, `aac`, `mp4`, `mov`) en `input/`. Un LaunchAgent de macOS (`local.whisper.input`) detecta el cambio y ejecuta `watch_input.py`, que:

1. Se salta los archivos ya listados en `processed.txt` o `failed.txt`.
2. Espera a que el archivo termine de copiarse.
3. Lee la hora de inicio de la grabación (metadata `creation_time`; si no existe, la fecha de creación del archivo) y le pone nombre:
   - Inicio entre **09:28 y 10:00** → `YYYY-MM-DD_daily`
   - Cualquier otra hora → `YYYY-MM-DD_meeting-HHMM`
   - Si el nombre ya existe en `output/`, agrega `-2`, `-3`…
4. Transcribe con `large-v3-turbo` en inglés, con opciones contra alucinaciones (`condition_on_previous_text=False`, `hallucination_silence_threshold`) y un `initial_prompt` con vocabulario del equipo (ver abajo).
5. Guarda `output/<nombre>_en.txt`, anota el archivo en `processed.txt` y muestra una notificación de macOS.

El audio se queda en `input/`. No hay traducción ni modelos de lenguaje.

La ventana del daily, el modelo y el idioma son constantes al inicio de `watch_input.py`.

El `initial_prompt` se lee de `initial_prompt.txt` (ignorado por git): escribe ahí los nombres de tus compañeros, proyectos y términos técnicos para que Whisper los escriba bien. Si no existe, usa uno genérico.

### Control de procesados

- `processed.txt`: una línea `archivo<TAB>nombre` por cada audio terminado. **Para reprocesar** un audio, borra su línea (y su `.txt` en `output/` si quieres conservar el mismo nombre).
- `failed.txt`: archivos que fallaron, para no reintentarlos en bucle. **Para reintentar**, borra su línea.
- Log en `logs/watch_input.log`.

Los tres están ignorados por git.

### Instalar / desinstalar el LaunchAgent

```bash
scripts/install_launchd.sh     # crea ~/Library/LaunchAgents/local.whisper.input.plist y lo carga
scripts/uninstall_launchd.sh   # lo descarga y borra el plist
```

También se puede ejecutar a mano: `.venv/bin/python watch_input.py`.

## Salida en `output/`

Carpeta plana, con la fecha primero para que ordenar por nombre sea cronológico:

```
output/
  2026-12-15_daily_en.txt
  2026-12-15_meeting-1044_en.txt
  2026-12-16_daily_en.txt
  grabacion_20260901_122452_632015_12b8fbc6.txt   ← de la app de Streamlit
```

## CLI: `transcribe_file.py`

```bash
.venv/bin/python transcribe_file.py input/archivo.m4a                  # mlx + turbo, idioma autodetectado
.venv/bin/python transcribe_file.py input/archivo.m4a --language en    # fuerza el idioma (recomendado)
.venv/bin/python transcribe_file.py input/archivo.m4a --translate      # además traduce al inglés
.venv/bin/python transcribe_file.py input/archivo.m4a --engine openai  # openai-whisper en CPU (lento)
```

- Guarda `output/<nombre-del-audio>_<idioma>.txt`.
- `--translate` solo traduce **hacia inglés** (limitación de Whisper) y usa `large-v3`, porque turbo no traduce bien.
- La autodetección de idioma usa solo los primeros 30 s; si el audio empieza con ruido puede equivocarse. Mejor pasar `--language`.

## App de Streamlit: `app.py`

```bash
.venv/bin/streamlit run app.py   # http://localhost:8501
```

1. Permite el acceso al micrófono y graba con el widget `st.audio_input`.
2. Elige modelo e idioma (`Automático` deja que Whisper lo detecte).
3. Pulsa `Transcribir`. El audio se guarda en `recordings/grabacion_<fecha>_<id>.wav` y el texto en `output/` con el mismo nombre.
4. En `Mis grabaciones` puedes reproducir, descargar el `.txt` o eliminar una grabación. El borrado valida el nombre, así que no permite path traversal.

Modelos: `tiny`/`base` rápidos y menos precisos, `small` equilibrado (default), `medium`/`large` mejor calidad pero lentos en CPU.

## Privacidad

El audio y el texto nunca salen de tu máquina. `mlx-whisper` consulta huggingface.co en cada ejecución para revisar si el modelo en caché está actualizado (no descarga nada si ya lo tienes); con `HF_HUB_OFFLINE=1` se evita esa consulta.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```
