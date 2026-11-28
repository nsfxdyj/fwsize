import tempfile
import unittest
from pathlib import Path

from fwsize.compare import compare
from fwsize.model import Symbol
from fwsize.output import comparison_dict, firmware_dict
from fwsize.report import render_report, write_report
from tests.test_compare import firmware, symbol


class ReportTests(unittest.TestCase):
    def test_scan_report_is_standalone_and_searchable(self):
        payload = firmware_dict(firmware([symbol("main", 48)]))

        html = render_report(payload)

        self.assertIn("application/json", html)
        self.assertIn("Search symbols", html)
        self.assertIn("Sort by", html)
        self.assertIn("Allocated sections", html)
        self.assertNotIn('src="http', html)
        self.assertNotIn('href="http', html)
        self.assertNotIn("@import", html)

    def test_elf_names_cannot_close_the_json_script(self):
        hostile = '</script><img src=x onerror="alert(1)">'
        payload = firmware_dict(firmware([
            Symbol(hostile, 0, 8, ".text<script>", "function", "global"),
        ]))

        html = render_report(payload)

        self.assertNotIn(hostile, html)
        self.assertIn("\\u003c/script\\u003e", html)
        self.assertNotIn(".innerHTML", html)
        self.assertNotIn("innerHTML", html)

    def test_diff_report_embeds_change_statuses_and_deltas(self):
        old = firmware([symbol("main", 48), symbol("unused", 16)])
        new = firmware([symbol("main", 80), symbol("added", 8)], flash=0x180)

        html = render_report(comparison_dict(compare(old, new)))

        self.assertIn("Build delta", html)
        self.assertIn('"flash_delta": 32', html)
        self.assertIn('"status": "added"', html)
        self.assertIn('"status": "removed"', html)
        self.assertIn("All changes", html)

    def test_writer_creates_utf8_html_file(self):
        payload = firmware_dict(firmware([Symbol("温度", 0, 8, ".data", "object", "global")]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.html"
            write_report(path, payload)
            html = path.read_text(encoding="utf-8")

        self.assertTrue(html.startswith("<!doctype html>"))
        self.assertIn("温度", html)
        self.assertIn('charset="utf-8"', html)


if __name__ == "__main__":
    unittest.main()
