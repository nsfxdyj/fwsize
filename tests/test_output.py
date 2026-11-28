import json
import tempfile
import unittest
from pathlib import Path

from fwsize.compare import compare
from fwsize.model import Symbol
from fwsize.output import (
    comparison_dict,
    firmware_dict,
    format_bytes,
    render_diff,
    render_scan,
    write_json,
)
from tests.test_compare import firmware, symbol


class OutputTests(unittest.TestCase):
    def test_formats_sizes_and_signed_deltas(self):
        self.assertEqual(format_bytes(512), "512 B")
        self.assertEqual(format_bytes(2048), "2.0 KiB")
        self.assertEqual(format_bytes(1024 * 1024), "1.0 MiB")
        self.assertEqual(format_bytes(32, signed=True), "+32 B")
        self.assertEqual(format_bytes(-2048, signed=True), "-2.0 KiB")
        self.assertEqual(format_bytes(0, signed=True), "0 B")

    def test_scan_json_contains_raw_accounting_and_symbol_metadata(self):
        image = firmware([symbol("main", 48, kind="function")])

        payload = firmware_dict(image)

        self.assertEqual(payload["kind"], "scan")
        self.assertEqual(payload["firmware"]["flash_bytes"], 0x160)
        self.assertEqual(payload["firmware"]["ram_bytes"], 0xA0)
        self.assertEqual(payload["firmware"]["symbols"][0]["name"], "main")
        self.assertEqual(payload["firmware"]["symbols"][0]["section"], ".text")

    def test_diff_json_contains_status_and_signed_integer_deltas(self):
        old = firmware([symbol("main", 48), symbol("unused", 16)])
        new = firmware([symbol("main", 80), symbol("added", 8)], flash=0x180)

        payload = comparison_dict(compare(old, new))

        self.assertEqual(payload["kind"], "diff")
        self.assertEqual(payload["flash_delta"], 0x20)
        by_name = {item["name"]: item for item in payload["symbols"]}
        self.assertEqual(by_name["main"]["delta"], 32)
        self.assertEqual(by_name["unused"]["status"], "removed")
        self.assertEqual(by_name["added"]["status"], "added")

    def test_terminal_scan_sorts_symbols_by_size(self):
        image = firmware([
            Symbol("small", 0, 8, ".text", "function", "local"),
            Symbol("large", 0, 64, ".text", "function", "global"),
        ])

        text = render_scan(image)

        self.assertLess(text.index("large"), text.index("small"))
        self.assertIn("flash", text.lower())
        self.assertIn("ram", text.lower())

    def test_terminal_diff_shows_old_new_and_delta(self):
        result = compare(firmware([symbol("main", 48)]), firmware([symbol("main", 80)], flash=0x180))

        text = render_diff(result)

        self.assertIn("main", text)
        self.assertIn("48 B", text)
        self.assertIn("80 B", text)
        self.assertIn("+32 B", text)

    def test_json_writer_preserves_utf8_and_writes_trailing_newline(self):
        image = firmware([Symbol("温度", 0, 8, ".data", "object", "global")])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scan.json"
            write_json(path, firmware_dict(image))
            raw = path.read_text(encoding="utf-8")

        self.assertTrue(raw.endswith("\n"))
        self.assertIn("温度", raw)
        self.assertEqual(json.loads(raw)["schema"], 1)


if __name__ == "__main__":
    unittest.main()
