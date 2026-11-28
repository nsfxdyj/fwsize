import struct
import tempfile
import unittest
from pathlib import Path

from fwsize.elf import ELFFormatError, load_elf
from tests.elf_factory import build_elf


class ELFParserTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.path = Path(self.tempdir.name) / "firmware.elf"

    def parse(self, data):
        self.path.write_bytes(data)
        return load_elf(self.path)

    def test_reads_sections_symbols_and_memory_totals(self):
        firmware = self.parse(build_elf())

        self.assertEqual(firmware.bits, 64)
        self.assertEqual(firmware.byte_order, "little")
        self.assertEqual(firmware.machine, 40)
        self.assertEqual(firmware.flash_bytes, 0x160)
        self.assertEqual(firmware.ram_bytes, 0xA0)
        self.assertEqual([section.name for section in firmware.sections], [
            ".text", ".rodata", ".data", ".bss", ".debug_info", ".symtab", ".strtab", ".shstrtab",
        ])
        self.assertEqual([(symbol.name, symbol.size, symbol.section) for symbol in firmware.symbols], [
            ("main", 48, ".text"), ("buffer", 16, ".data"),
        ])
        self.assertEqual(firmware.symbols[0].kind, "function")
        self.assertEqual(firmware.symbols[0].binding, "global")

    def test_reads_big_endian_elf32(self):
        firmware = self.parse(build_elf(bits=32, endian="big"))

        self.assertEqual(firmware.bits, 32)
        self.assertEqual(firmware.byte_order, "big")
        self.assertEqual(firmware.flash_bytes, 0x160)
        self.assertEqual(firmware.symbols[0].address, 0x08000000)

    def test_reads_dynamic_symbols_when_static_table_is_absent(self):
        firmware = self.parse(build_elf(dynamic=True))

        self.assertIn(".dynsym", [section.name for section in firmware.sections])
        self.assertEqual([symbol.name for symbol in firmware.symbols], ["main", "buffer"])

    def test_stripped_elf_still_has_section_usage(self):
        firmware = self.parse(build_elf(stripped=True))

        self.assertEqual(firmware.symbols, ())
        self.assertEqual(firmware.flash_bytes, 0x160)
        self.assertEqual(firmware.ram_bytes, 0xA0)

    def test_rejects_non_elf_input(self):
        with self.assertRaisesRegex(ELFFormatError, "not an ELF"):
            self.parse(b"not firmware")

    def test_rejects_truncated_section_table(self):
        data = bytearray(build_elf())
        struct.pack_into("<Q", data, 0x28, len(data) + 100)
        with self.assertRaisesRegex(ELFFormatError, "section table"):
            self.parse(data)

    def test_rejects_bad_section_name_offset(self):
        data = bytearray(build_elf())
        section_offset = struct.unpack_from("<Q", data, 0x28)[0]
        struct.pack_into("<I", data, section_offset + 64, 0xFFFF)
        with self.assertRaisesRegex(ELFFormatError, "string offset"):
            self.parse(data)

    def test_rejects_symbol_entry_smaller_than_abi_layout(self):
        data = bytearray(build_elf())
        section_offset = struct.unpack_from("<Q", data, 0x28)[0]
        symtab_header = section_offset + 6 * 64
        struct.pack_into("<Q", data, symtab_header + 56, 8)
        with self.assertRaisesRegex(ELFFormatError, "symbol entry"):
            self.parse(data)


if __name__ == "__main__":
    unittest.main()
