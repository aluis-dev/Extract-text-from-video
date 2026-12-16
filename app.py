from __future__ import annotations

import streamlit as st

from file_manager import (
    bytes_from_audio_input,
    delete_recording,
    list_recordings,
    save_recording_audio,
    save_transcription,
    temporary_audio_file,
)
from transcriber import load_model, transcribe_audio


MODEL_OPTIONS = ["tiny", "base", "small", "medium", "large"]
LANGUAGE_OPTIONS = {
    "Automático": None,
    "Español": "es",
    "English": "en",
}


@st.cache_resource(show_spinner=False)
def get_model(model_name: str):
    return load_model(model_name)


def init_state() -> None:
    st.session_state.setdefault("transcription", "")
    st.session_state.setdefault("saved_path", "")
    st.session_state.setdefault("audio_bytes", None)
    st.session_state.setdefault("audio_version", 0)
    st.session_state.setdefault("last_processed_version", -1)
    st.session_state.setdefault("recorder_version", 0)
    st.session_state.setdefault("active_recording_stem", "")
    st.session_state.setdefault("pending_transcription_error", "")


def reset_recorder() -> None:
    st.session_state.audio_bytes = None
    st.session_state.audio_version = 0
    st.session_state.last_processed_version = -1
    st.session_state.recorder_version += 1
    st.session_state.active_recording_stem = ""


def load_recordings() -> list[dict[str, object]]:
    return list_recordings()


def process_recording(model_name: str, language: str | None) -> None:
    audio_input = st.session_state.get("audio_input_widget")
    audio_bytes = bytes_from_audio_input(audio_input)
    st.session_state.audio_bytes = audio_bytes
    audio_path = save_recording_audio(audio_bytes)
    stem = audio_path.stem
    st.session_state.active_recording_stem = stem

    with temporary_audio_file(audio_bytes) as audio_path:
        model = get_model(model_name)
        transcription = transcribe_audio(model, audio_path, language)

    saved_path = save_transcription(transcription, stem)
    st.session_state.transcription = transcription
    st.session_state.saved_path = str(saved_path)
    st.session_state.last_processed_version = st.session_state.audio_version


def main() -> None:
    st.set_page_config(page_title="Transcriptor Whisper", page_icon="🎙️", layout="centered")
    init_state()

    st.title("Transcriptor local con Whisper")
    st.write("Graba desde el micrófono, transcribe en local y guarda el texto como TXT.")

    model_name = st.selectbox("Modelo de Whisper", MODEL_OPTIONS, index=2)
    st.caption("Modelos pequeños son más rápidos; los grandes suelen ser más precisos.")
    language_label = st.selectbox("Idioma", list(LANGUAGE_OPTIONS))
    language = LANGUAGE_OPTIONS[language_label]

    audio_input = st.audio_input("Grabar audio", key=f"audio_input_{st.session_state.recorder_version}")
    st.session_state.audio_input_widget = audio_input

    if audio_input is not None:
        if st.session_state.audio_bytes != bytes_from_audio_input(audio_input):
            st.session_state.audio_version += 1
        st.audio(audio_input)

    can_transcribe = audio_input is not None and st.session_state.audio_version != st.session_state.last_processed_version
    if st.button("Transcribir", type="primary", disabled=not can_transcribe):
        with st.spinner("Transcribiendo audio..."):
            try:
                process_recording(model_name, language)
                st.success("Transcripción completada")
                reset_recorder()
            except Exception as exc:
                st.error(f"No se pudo transcribir: {exc}")

    if st.session_state.transcription:
        st.subheader("Transcripción")
        st.text_area("Texto", st.session_state.transcription, height=240)

        if st.session_state.saved_path:
            st.write(f"Guardado en: `{st.session_state.saved_path}`")
            st.download_button(
                "Descargar TXT",
                data=st.session_state.transcription.encode("utf-8"),
                file_name="transcripcion.txt",
                mime="text/plain; charset=utf-8",
            )

    st.subheader("Mis grabaciones")
    recordings = load_recordings()
    if not recordings:
        st.caption("Todavía no hay grabaciones guardadas.")

    for recording in recordings:
        stem = str(recording["stem"])
        audio_path = recording["audio_path"]
        transcription = recording["transcription"]
        columns = st.columns([5, 1])
        with columns[0]:
            st.audio(str(audio_path))
            if transcription is None:
                st.caption("Transcripción pendiente o fallida.")
            else:
                st.text_area("Texto guardado", str(transcription), key=f"saved_{stem}", height=120)
                st.download_button(
                    "Descargar TXT",
                    data=str(transcription).encode("utf-8"),
                    file_name=f"{stem}.txt",
                    mime="text/plain; charset=utf-8",
                    key=f"download_{stem}",
                )
        with columns[1]:
            if st.button("Eliminar", key=f"delete_{stem}"):
                delete_recording(stem)
                st.rerun()


if __name__ == "__main__":
    main()

# .venv/bin/streamlit run app.py
# http://localhost:8501
