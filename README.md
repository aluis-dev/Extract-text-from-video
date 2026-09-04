# Transcriptor local con Whisper

Aplicación local en Streamlit para grabar audio desde el micrófono del navegador, transcribirlo con Whisper y guardar audio y texto localmente.

## Requisitos

- Python 3.12 recomendado
- FFmpeg instalado en el sistema
- Micrófono permitido en el navegador

## Instalación

```bash
pip install -r requirements.txt
```

Instalar FFmpeg si hace falta:

```bash
brew install ffmpeg
```

## Uso

```bash
streamlit run app.py
```

Flujo:

1. Abre la app en el navegador.
2. Permite el acceso al micrófono.
3. Graba con el widget nativo `st.audio_input`.
4. Pulsa `Transcribir`.
5. La grabación se guarda en local, la transcripción se asocia al mismo ID y el recorder se reinicia para una nueva toma.
6. Revisa `Mis grabaciones`, reproduce audio anterior, descarga el `.txt` o elimina una entrada.

## Persistencia

- El audio nuevo se guarda en `recordings/` como `grabacion_YYYYMMDD_HHMMSS_ffffff_<id>.wav`.
- La transcripción pareja se guarda en `output/` con el mismo stem y extensión `.txt`.
- La lista de `Mis grabaciones` se reconstruye desde disco, así que sobrevive a reruns y reinicios.
- Las grabaciones nuevas usan IDs únicos; las transcripciones TXT antiguas existentes en `output/` no se migran ni se borran.

## Eliminación

- El botón `✕` elimina solo la pareja audio+TXT del mismo stem.
- La app valida el stem antes de borrar, así que no permite borrado arbitrario por path traversal.
- Si la transcripción falla, el audio queda guardado sin TXT para que puedas reintentar o borrar manualmente desde la lista.

## Salida

- La descarga usa UTF-8.

## Modelos

- `tiny` y `base`: más rápidos, menos precisos.
- `small`: equilibrio recomendado por defecto.
- `medium` y `large`: mejor calidad, más lentos y pesados.

## Privacidad

Todo el procesamiento ocurre en tu máquina. El audio no se envía a servicios externos.

## Notas

- FFmpeg sigue siendo necesario por la dependencia de Whisper.
- Si el navegador bloquea el micrófono, revisa los permisos del sitio.
- `st.audio_input` se reinicia cambiando la key interna del widget después de guardar la grabación.
