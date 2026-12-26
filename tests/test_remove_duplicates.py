"""plan -> apply -> undo for remove-duplicates. No ExifTool calls on this path at all."""
import contextlib
import io
import pathlib
import unittest

from tests.helpers import PhotoTestCase, ns, photo, write


class RemoveDuplicatesTests(PhotoTestCase):
    def _plan(self, index, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return photo.make_plan(self.cfg, ns(**{"limit": None, "include_locked": False, **kwargs}), index)

    def _apply(self, index, plan_id, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return photo.apply_plan(self.cfg, ns(plan=plan_id, limit=None, include_locked=False, **kwargs), index)

    def _undo(self, index, plan_id):
        with contextlib.redirect_stdout(io.StringIO()):
            return photo.undo_plan(self.cfg, ns(plan=plan_id), index)

    def test_keeps_the_copy_with_a_sidecar_and_round_trips(self):
        content = b"same bytes everywhere"
        with_edit = write(self.library / "2026/09/2026-09-19_120000_dscf0001_aaaaaaaa.RAF", content)
        write(str(with_edit) + ".xmp", b"<xmp/>")
        plain_a = write(self.library / "2026/09/dup_a.RAF", content)
        plain_b = write(self.library / "100_FUJI/dup_b.RAF", content)

        index = photo.Index(self.cfg["state"])
        plan_id = self._plan(index)
        self.assertIsNotNone(plan_id)

        data = photo.load_plan(self.cfg, plan_id)
        self.assertEqual({m["keep"] for m in data["moves"]}, {str(with_edit)})
        self.assertEqual({m["move"] for m in data["moves"]}, {str(plain_a), str(plain_b)})

        self._apply(index, plan_id)
        self.assertTrue(with_edit.exists())
        self.assertFalse(plain_a.exists())
        self.assertFalse(plain_b.exists())
        holding = pathlib.Path(self.cfg["state"]) / "removed" / plan_id
        self.assertTrue(list(holding.rglob("dup_a.RAF")))

        self._undo(index, plan_id)
        self.assertTrue(plain_a.exists())
        self.assertTrue(plain_b.exists())
        self.assertEqual(plain_a.read_bytes(), content)

    def test_no_duplicates_makes_no_plan(self):
        write(self.library / "2026/09/2026-09-19_120000_dscf0001_aaaaaaaa.RAF", b"only one copy")
        index = photo.Index(self.cfg["state"])
        self.assertIsNone(self._plan(index))

    def test_limit_zero_means_zero_not_unlimited(self):
        # there IS a duplicate here, but --limit 0 must plan none of it - not "no limit"
        content = b"same bytes everywhere"
        write(self.library / "2026/09/dup_a.RAF", content)
        write(self.library / "100_FUJI/dup_b.RAF", content)
        index = photo.Index(self.cfg["state"])
        self.assertIsNone(self._plan(index, limit=0))

    def test_apply_refuses_a_plan_whose_files_changed(self):
        content = b"same bytes everywhere"
        kept = write(self.library / "2026/09/2026-09-19_120000_dscf0001_aaaaaaaa.RAF", content)
        write(str(kept) + ".xmp", b"<xmp/>")
        dup = write(self.library / "100_FUJI/dup.RAF", content)

        index = photo.Index(self.cfg["state"])
        plan_id = self._plan(index)
        dup.write_bytes(b"changed after the plan was made")

        with self.assertRaises(photo.Stop):
            self._apply(index, plan_id)
        self.assertTrue(dup.exists())  # nothing moved


if __name__ == "__main__":
    unittest.main()
