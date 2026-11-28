import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.elf_factory import build_elf


ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.directory = Path(self.tempdir.name)
        self.old = self.directory / "old.elf"
        self.new = self.directory / "new.elf"
        self.old.write_bytes(build_elf())
        self.new.write_bytes(build_elf(sizes={".text": 0x120}))

    def run_cli(self, *arguments):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.run(
            [sys.executable, "-m", "fwsize", *map(str, arguments)],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            timeout=15,
        )

    def test_scan_writes_json_and_html(self):
        json_path = self.directory / "scan.json"
        html_path = self.directory / "scan.html"

        result = self.run_cli("scan", self.old, "--json", json_path, "--html", html_path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("main", result.stdout)
        self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["kind"], "scan")
        self.assertIn("Search symbols", html_path.read_text(encoding="utf-8"))

    def test_diff_returns_one_when_growth_exceeds_budget(self):
        result = self.run_cli("diff", self.old, self.new, "--max-flash-delta", "31")

        self.assertEqual(result.returncode, 1)
        self.assertIn("flash", result.stderr.lower())
        self.assertIn("+32 B", result.stdout)

    def test_diff_returns_zero_at_growth_budget(self):
        result = self.run_cli("diff", self.old, self.new, "--max-flash-delta", "32")

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_growth_limit_does_not_leave_a_report(self):
        report = self.directory / "should-not-exist.json"

        result = self.run_cli(
            "diff", self.old, self.new,
            "--json", report, "--max-flash-delta", "not-a-size",
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid size", result.stderr)
        self.assertFalse(report.exists())

    def test_check_enforces_absolute_limits(self):
        failed = self.run_cli("check", self.old, "--flash", "351", "--ram", "160")
        passed = self.run_cli("check", self.old, "--flash", "352", "--ram", "160")

        self.assertEqual(failed.returncode, 1)
        self.assertIn("over by 1 B", failed.stderr)
        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertIn("within budget", passed.stdout.lower())

    def test_invalid_elf_has_concise_error(self):
        invalid = self.directory / "invalid.elf"
        invalid.write_bytes(b"not an elf")

        result = self.run_cli("scan", invalid)

        self.assertEqual(result.returncode, 2)
        self.assertIn("not an ELF", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_size_has_no_traceback(self):
        result = self.run_cli("check", self.old, "--flash", "1.5K")

        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid size", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_check_requires_a_budget(self):
        result = self.run_cli("check", self.old)

        self.assertEqual(result.returncode, 2)
        self.assertIn("at least one", result.stderr)

    def test_negative_top_count_is_rejected(self):
        result = self.run_cli("scan", self.old, "--top", "-1")

        self.assertEqual(result.returncode, 2)
        self.assertIn("non-negative", result.stderr)


if __name__ == "__main__":
    unittest.main()
