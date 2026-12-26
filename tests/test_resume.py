"""Resuming a sort that was interrupted partway through (finish_interrupted + carry_out).
No ExifTool needed: this only replays moves already recorded in a saved plan.
"""
import contextlib
import hashlib
import io
import unittest

from tests.helpers import PhotoTestCase, photo, write


class ResumeInterruptedPlanTests(PhotoTestCase):
    def _save_started_plan(self):
        content = b"whatever bytes"
        src = write(self.library / "100_FUJI/DSCF0001.RAF", content)
        dst = self.library / "2026/09/2026-09-19_120000_DSCF0001_aaaaaaaa.RAF"
        data = {
            "plan": photo.stamp(),
            "kind": "organise",
            "library": str(self.library),
            "status": "started",
            "moves": [{"move": str(src), "to": str(dst), "sha": hashlib.sha256(content).hexdigest(), "locked": False}],
        }
        photo.save_plan(self.cfg, data)
        return data, src, dst

    def test_finishes_a_started_plan_once_agreed(self):
        data, src, dst = self._save_started_plan()
        index = photo.Index(self.cfg["state"])
        self.addCleanup(index.lock.close)

        original_agreed, photo.agreed = photo.agreed, lambda question: True
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                photo.finish_interrupted(self.cfg, index, dry_run=False)
        finally:
            photo.agreed = original_agreed

        self.assertFalse(src.exists())
        self.assertTrue(dst.exists())
        self.assertEqual(photo.load_plan(self.cfg, data["plan"])["status"], "applied")

    def test_dry_run_leaves_it_untouched(self):
        data, src, dst = self._save_started_plan()
        index = photo.Index(self.cfg["state"])
        self.addCleanup(index.lock.close)

        with self.assertRaises(photo.Stop):
            with contextlib.redirect_stdout(io.StringIO()):
                photo.finish_interrupted(self.cfg, index, dry_run=True)

        self.assertTrue(src.exists())
        self.assertFalse(dst.exists())
        self.assertEqual(photo.load_plan(self.cfg, data["plan"])["status"], "started")


if __name__ == "__main__":
    unittest.main()
