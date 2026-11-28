import unittest

from fwsize.compare import compare
from fwsize.model import Firmware, Section, Symbol


def firmware(symbols=(), flash=0x160, ram=0xA0):
    sections = (
        Section(1, ".text", "PROGBITS", 0x6, 0, 0, flash),
        Section(2, ".data", "NOBITS", 0x3, 0, 0, ram),
    )
    return Firmware("fixture.elf", 64, "little", 40, sections, tuple(symbols))


def symbol(name, size, section=".text", kind="function"):
    return Symbol(name, 0, size, section, kind, "local")


class ComparisonTests(unittest.TestCase):
    def test_reports_added_removed_and_changed_symbols(self):
        old = firmware([
            symbol("main", 48), symbol("buffer", 16, ".data", "object"), symbol("unused", 32),
        ])
        new = firmware([
            symbol("main", 80), symbol("buffer", 16, ".data", "object"), symbol("new_helper", 12),
        ], flash=0x180)

        result = compare(old, new)

        self.assertEqual(result.flash_delta, 0x20)
        self.assertEqual(result.ram_delta, 0)
        self.assertEqual({change.name: change.delta for change in result.symbols}, {
            "main": 32, "unused": -32, "new_helper": 12,
        })
        self.assertEqual({change.status for change in result.symbols}, {"added", "removed", "changed"})

    def test_aggregates_duplicate_static_symbols(self):
        old = firmware([symbol("helper", 8), symbol("helper", 8)])
        new = firmware([symbol("helper", 20)])

        result = compare(old, new)

        self.assertEqual(len(result.symbols), 1)
        self.assertEqual(result.symbols[0].old_size, 16)
        self.assertEqual(result.symbols[0].new_size, 20)
        self.assertEqual(result.symbols[0].delta, 4)

    def test_same_name_in_different_sections_keeps_separate_identities(self):
        old = firmware([symbol("state", 4, ".data", "object")])
        new = firmware([
            symbol("state", 4, ".data", "object"),
            symbol("state", 8, ".bss", "object"),
        ])

        result = compare(old, new)

        self.assertEqual(len(result.symbols), 1)
        self.assertEqual(result.symbols[0].section, ".bss")
        self.assertEqual(result.symbols[0].status, "added")

    def test_reports_changed_sections_and_ignores_unchanged_sections(self):
        old = firmware()
        new = Firmware("new.elf", 64, "little", 40, (
            Section(1, ".text", "PROGBITS", 0x6, 0, 0, 0x180),
            Section(2, ".data", "PROGBITS", 0x3, 0, 0, 0xA0),
            Section(3, ".noinit", "NOBITS", 0x3, 0, 0, 0x20),
        ), ())

        result = compare(old, new)

        self.assertEqual({change.name: change.delta for change in result.sections}, {
            ".text": 0x20, ".noinit": 0x20,
        })

    def test_identical_build_has_no_symbol_changes(self):
        result = compare(firmware([symbol("main", 48)]), firmware([symbol("main", 48)]))

        self.assertEqual(result.symbols, ())
        self.assertEqual(result.sections, ())
        self.assertEqual(result.flash_delta, 0)


if __name__ == "__main__":
    unittest.main()
