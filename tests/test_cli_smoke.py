"""A black-box check that every documented command is still wired up in argparse."""
import subprocess
import sys
import unittest

from tests.helpers import SCRIPT


class CliSmokeTests(unittest.TestCase):
    def test_help_lists_every_command(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        for command in ("setup", "import", "check", "audit", "cleanup", "find-duplicates", "find", "remove-duplicates", "undo"):
            self.assertIn(command, result.stdout)

    def test_unknown_command_is_an_error(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "not-a-command"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
