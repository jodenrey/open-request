"""Exercise the CLI in isolated working directories."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().with_name("main.py")


class MainCLITests(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory(prefix="open-requests-test-")
        self.addCleanup(temporary_directory.cleanup)
        self.working_directory = Path(temporary_directory.name)
        self.output_path = self.working_directory / "open_requests.csv"

    def run_cli(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *arguments],
            cwd=self.working_directory,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )

    def test_successful_export(self) -> None:
        result = self.run_cli()

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertTrue(self.output_path.is_file())

        # The complete content verifies the header, filtering, first title,
        # deduplication, record order, comma escaping, and line endings.
        expected_content = (
            b"id,title\r\n"
            b"R1,Check meter\r\n"
            b'R3,"Review pump, then log"\r\n'
        )
        self.assertEqual(self.output_path.read_bytes(), expected_content)

    def test_page_2_failure_preserves_existing_csv(self) -> None:
        original_content = b"id,title\r\nOLD1,Previously exported request\r\n"
        self.output_path.write_bytes(original_content)

        result = self.run_cli("--fail-page-2")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("/requests?page=2", result.stderr)
        self.assertIn("HTTP 503", result.stderr)
        self.assertEqual(self.output_path.read_bytes(), original_content)

    def test_page_2_failure_does_not_create_csv(self) -> None:
        self.assertFalse(self.output_path.exists())

        result = self.run_cli("--fail-page-2")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("/requests?page=2", result.stderr)
        self.assertIn("HTTP 503", result.stderr)
        self.assertFalse(self.output_path.exists())


if __name__ == "__main__":
    unittest.main()
