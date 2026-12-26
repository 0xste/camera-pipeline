"""audit() on unsorted files needs no ExifTool call: metadata() on an empty path list is a no-op."""
import contextlib
import io
import unittest

from tests.helpers import PhotoTestCase, ns, photo, write


class AuditTests(PhotoTestCase):
    def _audit(self, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return photo.do_audit(self.cfg, ns(fix=False, list=False, include_locked=False, limit=None, **kwargs))

    def test_flags_unsorted_and_duplicate_files(self):
        content = b"not sorted yet"
        write(self.library / "100_FUJI/DSCF0001.RAF", content)
        write(self.library / "100_FUJI/DSCF0002.RAF", content)  # duplicate, also unsorted

        code = self._audit()
        self.assertEqual(code, 1)
        self.assertIn("Not sorted yet", self.output())
        self.assertIn("Stored more than once", self.output())

    def test_clean_sorted_free_library_is_nothing_out_of_place(self):
        code = self._audit()
        self.assertEqual(code, 0)
        self.assertIn("Nothing out of place.", self.output())


if __name__ == "__main__":
    unittest.main()
