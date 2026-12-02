import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestUiSmoke(unittest.TestCase):
    def test_pages_run_with_stubs(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "smoke_ui_fake.py")],
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
