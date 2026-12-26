"""Naming is pure string/regex logic — no files, no ExifTool, just inputs and outputs."""
import unittest

from tests.helpers import photo


class NewNameTests(unittest.TestCase):
    def test_uses_capture_time_and_short_code(self):
        # new_name keeps the camera's original case (DSCF3001), unlike camera_name(lower=True)
        tags = {"DateTimeOriginal": "2026:09:19 13:26:32"}
        folder, name = photo.new_name("DSCF3001.RAF", "a1b2c3d4e5f60000", tags)
        self.assertEqual(folder, "2026/09")
        self.assertEqual(name, "2026-09-19_132632_DSCF3001_a1b2c3d4.RAF")

    def test_long_code_on_request(self):
        tags = {"DateTimeOriginal": "2026:09:19 13:26:32"}
        _, name = photo.new_name("DSCF3001.RAF", "a1b2c3d4e5f60000", tags, code_length=16)
        self.assertTrue(name.endswith("_a1b2c3d4e5f60000.RAF"))

    def test_missing_capture_time_goes_undated(self):
        folder, name = photo.new_name("DSCF3001.RAF", "a1b2c3d4", {})
        self.assertEqual(folder, "undated")
        self.assertEqual(name, "undated_DSCF3001_a1b2c3d4.RAF")

    def test_zero_capture_time_goes_undated(self):
        tags = {"DateTimeOriginal": "0000:00:00 00:00:00"}
        folder, _ = photo.new_name("DSCF3001.RAF", "a1b2c3d4", tags)
        self.assertEqual(folder, "undated")


class CameraNameTests(unittest.TestCase):
    def test_from_original_camera_file(self):
        self.assertEqual(photo.camera_name("DSCF3001.RAF"), "dscf3001")

    def test_from_already_sorted_name(self):
        self.assertEqual(photo.camera_name("2026-09-19_132632_dscf3001_a1b2c3d4.RAF"), "dscf3001")

    def test_strips_lightroom_duplicate_suffix(self):
        self.assertEqual(photo.camera_name("2026-09-19_132632_dscf3001-2_a1b2c3d4.RAF"), "dscf3001")

    def test_unsorted_keeps_original_case_when_lower_is_false(self):
        self.assertEqual(photo.camera_name("DSCF3001.RAF", lower=False), "DSCF3001")


class NameCandidatesTests(unittest.TestCase):
    def test_tries_short_code_then_long_code_in_order(self):
        tags = {"DateTimeOriginal": "2026:09:19 13:26:32"}
        sha = "a1b2c3d4e5f6070809101112131415161718192021222324252627282930ff"
        short, long = photo.name_candidates("DSCF3001.RAF", sha, tags)
        self.assertEqual(short, photo.new_name("DSCF3001.RAF", sha, tags, 8))
        self.assertEqual(long, photo.new_name("DSCF3001.RAF", sha, tags, 16))
        self.assertNotEqual(short[1], long[1])


class ChangedSinceImportTests(unittest.TestCase):
    def test_matching_code_is_unchanged(self):
        path = "2026-09-19_132632_dscf3001_a1b2c3d4.RAF"
        self.assertFalse(photo.changed_since_import(path, "a1b2c3d4" + "00" * 28))

    def test_mismatched_code_is_changed(self):
        path = "2026-09-19_132632_dscf3001_a1b2c3d4.RAF"
        self.assertTrue(photo.changed_since_import(path, "ffffffff" + "00" * 28))

    def test_old_style_name_is_never_flagged(self):
        self.assertFalse(photo.changed_since_import("DSCF3001.RAF", "anything"))


if __name__ == "__main__":
    unittest.main()
