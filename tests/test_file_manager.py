from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import file_manager


class FileManagerTests(unittest.TestCase):
    def test_temporary_audio_file_cleans_up(self):
        with file_manager.temporary_audio_file(b"abc") as audio_path:
            self.assertTrue(audio_path.exists())
            self.assertEqual(audio_path.read_bytes(), b"abc")
        self.assertFalse(audio_path.exists())

    def test_save_transcription_writes_utf8_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(file_manager, "OUTPUT_DIR", Path(temp_dir)):
                with patch.object(file_manager, "datetime") as datetime_mock:
                    datetime_mock.now.return_value.strftime.return_value = "20260102_030405"
                    output_path = file_manager.save_transcription("hola mundo", "grabacion_20260102_030405_000000_abcd1234")

                self.assertEqual(output_path.name, "grabacion_20260102_030405_000000_abcd1234.txt")
                self.assertEqual(output_path.read_text(encoding="utf-8"), "hola mundo\n")

    def test_save_list_and_delete_recordings(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            recordings_dir = base / "recordings"
            output_dir = base / "output"
            with patch.object(file_manager, "RECORDINGS_DIR", recordings_dir), patch.object(file_manager, "OUTPUT_DIR", output_dir):
                stem_old = "grabacion_20260101_010101_000001_abcd1234"
                stem_new = "grabacion_20260102_020202_000002_efef5678"
                file_manager.save_recording_audio(b"old", stem_old)
                file_manager.save_recording_audio(b"new", stem_new)
                file_manager.save_transcription("vieja", stem_old)
                file_manager.save_transcription("nueva", stem_new)

                recordings = file_manager.list_recordings()

                self.assertEqual([item["stem"] for item in recordings], [stem_new, stem_old])
                self.assertTrue(recordings[0]["has_transcription"])
                self.assertEqual(recordings[0]["transcription"], "nueva")

                file_manager.delete_recording(stem_old)

                self.assertFalse((recordings_dir / f"{stem_old}.wav").exists())
                self.assertFalse((output_dir / f"{stem_old}.txt").exists())
                self.assertTrue((recordings_dir / f"{stem_new}.wav").exists())
                self.assertTrue((output_dir / f"{stem_new}.txt").exists())

    def test_delete_recording_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(file_manager, "RECORDINGS_DIR", Path(temp_dir) / "recordings"), patch.object(file_manager, "OUTPUT_DIR", Path(temp_dir) / "output"):
                with self.assertRaises(ValueError):
                    file_manager.delete_recording("../secret")

    def test_build_recording_stem_has_expected_shape(self):
        with patch.object(file_manager, "datetime") as datetime_mock:
            datetime_mock.now.return_value.strftime.return_value = "20260102_030405_123456"
            with patch.object(file_manager, "uuid4") as uuid4_mock:
                uuid4_mock.return_value.hex = "abcdef1234567890"
                stem = file_manager.build_recording_stem()

        self.assertRegex(stem, r"^grabacion_20260102_030405_123456_[a-f0-9]{8}$")


if __name__ == "__main__":
    unittest.main()
