from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

import app


class SessionState(dict):
    def __getattr__(self, item):
        try:
            return self[item]
        except KeyError as exc:
            raise AttributeError(item) from exc

    def __setattr__(self, key, value):
        self[key] = value


class AppTests(unittest.TestCase):
    def test_init_state_sets_defaults(self):
        session_state = SessionState()
        with patch.object(app.st, "session_state", session_state):
            app.init_state()

        self.assertEqual(session_state["transcription"], "")
        self.assertEqual(session_state["recorder_version"], 0)
        self.assertEqual(session_state["pending_transcription_error"], "")

    def test_reset_recorder_advances_widget_version(self):
        session_state = SessionState(audio_bytes=b"abc", audio_version=4, last_processed_version=4, recorder_version=2, active_recording_stem="stem")
        with patch.object(app.st, "session_state", session_state):
            app.reset_recorder()

        self.assertIsNone(session_state["audio_bytes"])
        self.assertEqual(session_state["audio_version"], 0)
        self.assertEqual(session_state["last_processed_version"], -1)
        self.assertEqual(session_state["recorder_version"], 3)
        self.assertEqual(session_state["active_recording_stem"], "")

    def test_load_recordings_delegates(self):
        sentinel = [{"stem": "x"}]
        with patch.object(app, "list_recordings", return_value=sentinel) as list_recordings:
            self.assertIs(app.load_recordings(), sentinel)
            list_recordings.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
