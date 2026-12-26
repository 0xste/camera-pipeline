"""do_import() with nothing new on the card: metadata() is called with an empty list, so this
needs no ExifTool call either. The copy-and-rename path (new files) does need ExifTool to read
DateTimeOriginal, and is exercised only when it's available.
"""
import contextlib
import io
import shutil
import unittest

from tests.helpers import PhotoTestCase, ns, photo, write


class ImportDuplicateDetectionTests(PhotoTestCase):
    def _import(self, card=None, folder=None, **kwargs):
        args = ns(folder=folder, card=str(card) if card else None, limit=None,
                  include_jpgs=False, dry_run=False, restore=False, **kwargs)
        with contextlib.redirect_stdout(io.StringIO()):
            return photo.do_import(self.cfg, args)

    def test_a_card_that_only_duplicates_the_library_copies_nothing(self):
        content = b"already on the mac"
        write(self.library / "2026/09/2026-09-19_120000_dscf0001_aaaaaaaa.RAF", content)
        card = write(self.tmp / "card/DCIM/100_FUJI/DSCF0001.RAF", content).parent.parent

        code = self._import(card=card)
        self.assertEqual(code, 0)
        self.assertIn("New: 0", self.output())
        # nothing new landed anywhere else in the library
        self.assertEqual(len(list(self.library.rglob("*.RAF"))), 1)

    def test_refuses_a_missing_library(self):
        shutil.rmtree(self.library)
        card = write(self.tmp / "card/DCIM/100_FUJI/DSCF0001.RAF", b"x").parent.parent
        with self.assertRaises(photo.Stop):
            self._import(card=card)

    def test_refuses_both_a_folder_and_a_card(self):
        with self.assertRaises(photo.Stop):
            self._import(card=self.tmp, folder=str(self.library))


@unittest.skipUnless(shutil.which("exiftool"), "ExifTool isn't installed, so copying new files can't be tested here")
class ImportCopiesNewFilesTests(PhotoTestCase):
    def test_a_new_raw_is_copied_and_renamed(self):
        card = write(self.tmp / "card/DCIM/100_FUJI/DSCF0001.RAF", b"a brand new photo").parent.parent
        args = ns(folder=None, card=str(card), limit=None, include_jpgs=False, dry_run=False, restore=False)
        with contextlib.redirect_stdout(io.StringIO()):
            code = photo.do_import(self.cfg, args)
        self.assertEqual(code, 0)
        self.assertEqual(len(list(self.library.rglob("*.RAF"))), 1)


if __name__ == "__main__":
    unittest.main()
