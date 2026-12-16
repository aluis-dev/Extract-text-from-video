import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import watch_input as w


def local(h, m):
    return datetime(2026, 12, 15, h, m).astimezone()


class DailyWindowTests(unittest.TestCase):
    def test_edges(self):
        self.assertFalse(w.is_daily(local(9, 27)))
        self.assertTrue(w.is_daily(local(9, 28)))
        self.assertTrue(w.is_daily(local(10, 0)))
        self.assertFalse(w.is_daily(local(10, 1)))


class NamingTests(unittest.TestCase):
    def test_names_and_collisions(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.assertEqual(w.choose_base(local(10, 44), out), "2026-12-15_meeting-1044")
            (out / "2026-12-15_meeting-1044_en.txt").write_text("x")
            self.assertEqual(w.choose_base(local(10, 44), out), "2026-12-15_meeting-1044-2")
            (out / "2026-12-15_meeting-1044-2_en.txt").write_text("x")
            self.assertEqual(w.choose_base(local(10, 44), out), "2026-12-15_meeting-1044-3")
            self.assertEqual(w.choose_base(local(9, 30), out), "2026-12-15_daily")


class CreationTimeTests(unittest.TestCase):
    def test_ffprobe_utc_to_local(self):
        fake = mock.Mock(stdout='{"format":{"tags":{"creation_time":"2026-12-15T15:30:00.000000Z"}}}')
        with mock.patch.object(w.subprocess, "run", return_value=fake):
            dt = w.probe_creation_time(Path("a.m4a"))
        self.assertEqual(dt, datetime(2026, 12, 15, 15, 30, tzinfo=timezone.utc))
        self.assertIsNotNone(dt.tzinfo)

    def test_fallback_to_birthtime(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.m4a"
            p.write_text("x")
            with mock.patch.object(w, "probe_creation_time", return_value=None):
                dt = w.recording_start(p)
            self.assertAlmostEqual(dt.timestamp(), p.stat().st_birthtime, delta=1)


class RunPassTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "input").mkdir()
        (root / "output").mkdir()
        self.root = root
        patches = {
            "INPUT_DIR": root / "input", "OUTPUT_DIR": root / "output",
            "PROCESSED_FILE": root / "processed.txt", "FAILED_FILE": root / "failed.txt",
        }
        for k, v in patches.items():
            p = mock.patch.object(w, k, v)
            p.start()
            self.addCleanup(p.stop)
        for name in ("wait_until_stable",):
            p = mock.patch.object(w, name, side_effect=lambda f: f)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(w, "notify")
        self.notify = p.start()
        self.addCleanup(p.stop)
        p = mock.patch.object(w, "recording_start", return_value=local(9, 30))
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def test_success_and_processed_skip(self):
        (self.root / "input" / "a.m4a").write_text("x")
        (self.root / "input" / ".hidden.m4a").write_text("x")
        (self.root / "input" / "old.m4a").write_text("x")
        (self.root / "input" / "notes.txt").write_text("x")
        (self.root / "processed.txt").write_text("old.m4a\tfoo\n")
        result = {"segments": [
            {"start": 0, "end": 1, "text": " Hi"},
            {"start": 1.2, "end": 2, "text": " there"},
            {"start": 5, "end": 6, "text": " Next"},
        ]}
        with mock.patch.object(w, "transcribe", return_value=result) as t:
            w.run_pass()
        t.assert_called_once()
        out = (self.root / "output" / "2026-12-15_daily_en.txt").read_text()
        self.assertEqual(out, "Hi there\n\nNext\n")
        self.assertIn("a.m4a\t2026-12-15_daily", (self.root / "processed.txt").read_text())
        self.assertEqual(w.run_pass(), 0)

    def test_failure_goes_to_failed(self):
        (self.root / "input" / "bad.m4a").write_text("x")
        with mock.patch.object(w, "transcribe", side_effect=RuntimeError("boom")):
            w.run_pass()
        self.assertEqual((self.root / "failed.txt").read_text(), "bad.m4a\n")
        self.assertFalse((self.root / "processed.txt").exists())
        self.assertEqual(w.run_pass(), 0)


if __name__ == "__main__":
    unittest.main()
