"""fingerprint() and the Index cache — real files on disk, no ExifTool involved."""
import hashlib
import unittest

from tests.helpers import PhotoTestCase, photo, write


class FingerprintTests(PhotoTestCase):
    def test_matches_hashlib(self):
        path = write(self.tmp / "a.raf", b"hello world")
        sha, md5 = photo.fingerprint(str(path))
        self.assertEqual(sha, hashlib.sha256(b"hello world").hexdigest())
        self.assertEqual(md5, hashlib.md5(b"hello world").hexdigest())

    def test_copy_to_writes_identical_bytes(self):
        src = write(self.tmp / "a.raf", b"hello world")
        dst = self.tmp / "copy.raf"
        with open(dst, "wb") as out:
            sha, _ = photo.fingerprint(str(src), copy_to=out)
        self.assertEqual(dst.read_bytes(), b"hello world")
        self.assertEqual(sha, hashlib.sha256(b"hello world").hexdigest())


class IndexTests(PhotoTestCase):
    def test_scan_returns_correct_fingerprint(self):
        path = write(self.library / "a.raf", b"hello")
        index = photo.Index(self.cfg["state"])
        result = index.scan([str(path)], "library", "test")
        self.assertEqual(result[str(path)][0], photo.fingerprint(str(path))[0])

    def test_scan_is_cached_on_second_call(self):
        path = write(self.library / "a.raf", b"hello")
        index = photo.Index(self.cfg["state"])
        first = index.scan([str(path)], "library", "test")
        second = index.scan([str(path)], "library", "test")
        self.assertEqual(first, second)

    def test_seen_remembers_sha_after_the_file_is_gone(self):
        path = write(self.library / "a.raf", b"hello")
        sha = photo.fingerprint(str(path))[0]
        index = photo.Index(self.cfg["state"])
        index.scan([str(path)], "library", "test")
        path.unlink()
        self.assertIn(sha, index.seen())

    def test_a_second_index_on_the_same_state_dir_is_refused(self):
        self.first = photo.Index(self.cfg["state"])  # kept alive so its flock isn't released by GC
        with self.assertRaises(photo.Stop):
            photo.Index(self.cfg["state"])


if __name__ == "__main__":
    unittest.main()
