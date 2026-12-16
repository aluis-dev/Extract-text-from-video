from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import types

import transcriber


class TranscriberTests(unittest.TestCase):
    def test_load_model_delegates_to_whisper(self):
        sentinel = object()
        fake_whisper = types.SimpleNamespace(load_model=Mock(return_value=sentinel))
        with patch("transcriber.importlib.import_module", return_value=fake_whisper) as import_module:
            self.assertIs(transcriber.load_model("small"), sentinel)
            import_module.assert_called_once_with("whisper")
            fake_whisper.load_model.assert_called_once_with("small")

    def test_transcribe_audio_detects_language_automatically_by_default(self):
        model = Mock()
        model.transcribe.return_value = {"text": "  hola mundo  "}

        text = transcriber.transcribe_audio(model, Path("audio.wav"))

        self.assertEqual(text, "hola mundo")
        model.transcribe.assert_called_once_with("audio.wav", fp16=False)

    def test_transcribe_audio_uses_selected_language_and_fp16_false(self):
        model = Mock()
        model.transcribe.return_value = {"text": "  hello world  "}

        text = transcriber.transcribe_audio(model, Path("audio.wav"), "en")

        self.assertEqual(text, "hello world")
        model.transcribe.assert_called_once_with("audio.wav", fp16=False, language="en")


if __name__ == "__main__":
    unittest.main()
