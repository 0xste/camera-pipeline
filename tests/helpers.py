"""Shared test setup: load the `photo` script as a module and build scratch config.

Nothing here touches a real photo library — every test gets its own throwaway
library/exports/state under a temp directory, removed when the test ends.
"""
import importlib.util
import pathlib
import shutil
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "photo"

# `photo` has no .py extension, so it needs an explicit loader rather than
# the usual spec_from_file_location(path) shortcut.
_loader = SourceFileLoader("photo_cli", str(SCRIPT))
_spec = importlib.util.spec_from_loader("photo_cli", _loader)
photo = importlib.util.module_from_spec(_spec)
_loader.exec_module(photo)


def ns(**kwargs):
    """A throwaway argparse.Namespace stand-in: ns(limit=None, dry_run=True, ...)."""
    return SimpleNamespace(**kwargs)


def write(path, content=b"x"):
    """Write a file (making its parent folders), returning its Path."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return path


class PhotoTestCase(unittest.TestCase):
    """A scratch library/exports/state under a fresh temp dir, torn down automatically."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="photo-pipeline-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.library = self.tmp / "library"
        self.exports = self.tmp / "exports"
        self.state = self.tmp / "state"
        for folder in (self.library, self.exports, self.state):
            folder.mkdir()
        self.cfg = {
            "library": str(self.library),
            "exports": str(self.exports),
            "state": str(self.state),
            "exiftool": "exiftool",  # unused by any test that keeps metadata() calls empty-paths
            "amazon": str(self.tmp / "amazon"),
        }
        photo.REPORT.clear()

    def output(self):
        """Everything said() during the test so far, as one string."""
        return "\n".join(photo.REPORT)
