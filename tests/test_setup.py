import json
import os
import unittest
from unittest import mock

from tests.helpers import PhotoTestCase, photo


class SetupTests(PhotoTestCase):
    def run_setup(self, *answers):
        config = self.tmp / "config.json"
        with mock.patch.dict(os.environ, {"PHOTO_CONFIG": str(config)}), \
                mock.patch("builtins.input", side_effect=answers):
            photo.do_setup(None, None)
        return config

    def answers(self, save):
        # exiftool is stood in for by any program that runs
        return ["/bin/ls", str(self.library), str(self.library / "inside"),  # overlap: asked again
                str(self.tmp / "new exports"), str(self.state), str(self.tmp / "amazon"), save]

    def test_saves_after_yes(self):
        config = self.run_setup(*self.answers("yes"))
        saved = json.loads(config.read_text())
        self.assertEqual(saved["exports"], str(self.tmp / "new exports"))
        self.assertTrue((self.tmp / "new exports").is_dir())
        self.assertIn("overlaps", self.output())

    def test_saying_no_writes_nothing(self):
        config = self.run_setup(*self.answers("no"))
        self.assertFalse(config.exists())
        self.assertFalse((self.tmp / "new exports").exists())

    def test_first_run_forces_setup(self):
        config = self.tmp / "config.json"
        with mock.patch.dict(os.environ, {"PHOTO_CONFIG": str(config)}), \
                mock.patch("sys.argv", ["photo", "find-duplicates"]), \
                mock.patch("builtins.input", side_effect=self.answers("yes")):
            self.assertEqual(photo.main(), 0)
        self.assertTrue(config.exists())
        self.assertIn("No duplicates", self.output())


if __name__ == "__main__":
    unittest.main()
