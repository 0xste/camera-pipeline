"""do_cleanup() with no card: a pure read-only check of state/removed/, no ExifTool needed."""
import contextlib
import io
import pathlib
import unittest

from tests.helpers import PhotoTestCase, ns, photo, write


class CleanupTests(PhotoTestCase):
    def _cleanup(self, **kwargs):
        # an explicit, empty, scratch "card" - never the real /Volumes on the machine running this
        no_card = self.tmp / "no_card"
        no_card.mkdir(exist_ok=True)
        with contextlib.redirect_stdout(io.StringIO()):
            return photo.do_cleanup(self.cfg, ns(card=str(no_card), skip_jpgs=False, **kwargs))

    def test_dotfiles_in_the_holding_folder_are_not_treated_as_held_duplicates(self):
        # state/removed/.gitkeep (tracked in git so the folder exists after a fresh clone)
        # must not be mistaken for an actual removed duplicate awaiting verification.
        write(pathlib.Path(self.cfg["state"]) / "removed" / ".gitkeep", b"")
        code = self._cleanup()
        self.assertEqual(code, 0)
        self.assertIn("Removed duplicates: none.", self.output())

    def test_an_unverifiable_held_duplicate_is_flagged(self):
        write(pathlib.Path(self.cfg["state"]) / "removed" / "20260101-000000" / "2026/09/dup.RAF", b"a removed duplicate")
        code = self._cleanup()
        self.assertEqual(code, 1)
        self.assertIn("KEEP THEM", self.output())


if __name__ == "__main__":
    unittest.main()
