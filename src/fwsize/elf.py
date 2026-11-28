import struct
from pathlib import Path

from .model import Firmware, Section, Symbol


SECTION_KINDS = {
    0: "NULL",
    1: "PROGBITS",
    2: "SYMTAB",
    3: "STRTAB",
    4: "RELA",
    6: "DYNAMIC",
    7: "NOTE",
    8: "NOBITS",
    9: "REL",
    11: "DYNSYM",
}
SYMBOL_KINDS = {
    0: "other",
    1: "object",
    2: "function",
    5: "common",
    6: "tls",
}
BINDINGS = {0: "local", 1: "global", 2: "weak"}


class ELFFormatError(ValueError):
    pass


def load_elf(path):
    source = Path(path)
    data = source.read_bytes()
    if len(data) < 16 or data[:4] != b"\x7fELF":
        raise ELFFormatError(f"{source}: not an ELF file")
    if data[4] not in (1, 2):
        raise ELFFormatError(f"{source}: unsupported ELF class {data[4]}")
    if data[5] not in (1, 2):
        raise ELFFormatError(f"{source}: unsupported ELF byte order {data[5]}")

    bits = 32 if data[4] == 1 else 64
    order = "<" if data[5] == 1 else ">"
    header_format = order + ("HHIIIIIHHHHHH" if bits == 32 else "HHIQQQIHHHHHH")
    header_size = struct.calcsize(header_format) + 16
    if len(data) < header_size:
        raise ELFFormatError(f"{source}: truncated ELF header")
    header = struct.unpack_from(header_format, data, 16)
    machine = header[1]
    shoff = header[5]
    shentsize = header[10]
    shnum = header[11]
    shstrndx = header[12]
    expected_shentsize = 40 if bits == 32 else 64

    if shnum == 0:
        if shoff:
            raise ELFFormatError(f"{source}: extended section numbering is not supported")
        return Firmware(str(source), bits, "little" if order == "<" else "big", machine, (), ())
    if shentsize < expected_shentsize:
        raise ELFFormatError(f"{source}: section entry size is too small")
    if shoff < header_size or shoff + shentsize * shnum > len(data):
        raise ELFFormatError(f"{source}: section table lies outside the file")
    if shstrndx >= shnum:
        raise ELFFormatError(f"{source}: invalid section-name table index")

    section_format = order + ("IIIIIIIIII" if bits == 32 else "IIQQQQIIQQ")
    raw_sections = []
    for index in range(shnum):
        values = struct.unpack_from(section_format, data, shoff + index * shentsize)
        raw_sections.append({
            "name_offset": values[0],
            "type": values[1],
            "flags": values[2],
            "address": values[3],
            "offset": values[4],
            "size": values[5],
            "link": values[6],
            "entsize": values[9],
        })

    name_bytes = _section_data(data, raw_sections[shstrndx], source)
    sections = []
    for index, raw in enumerate(raw_sections):
        if index == 0:
            continue
        name = _string(name_bytes, raw["name_offset"], source, "section")
        sections.append(Section(
            index=index,
            name=name,
            kind=SECTION_KINDS.get(raw["type"], f"TYPE_{raw['type']}"),
            flags=raw["flags"],
            address=raw["address"],
            offset=raw["offset"],
            size=raw["size"],
        ))

    raw_symbols = next((item for item in raw_sections if item["type"] == 2), None)
    if raw_symbols is None:
        raw_symbols = next((item for item in raw_sections if item["type"] == 11), None)
    symbols = () if raw_symbols is None else _read_symbols(
        data, raw_sections, raw_symbols, sections, bits, order, source
    )
    return Firmware(
        source=str(source),
        bits=bits,
        byte_order="little" if order == "<" else "big",
        machine=machine,
        sections=tuple(sections),
        symbols=symbols,
    )


def _read_symbols(data, raw_sections, table, sections, bits, order, source):
    expected_size = 16 if bits == 32 else 24
    if table["entsize"] < expected_size:
        raise ELFFormatError(f"{source}: symbol entry size is too small")
    if table["size"] % table["entsize"]:
        raise ELFFormatError(f"{source}: partial symbol entry")
    if table["link"] >= len(raw_sections):
        raise ELFFormatError(f"{source}: invalid symbol string table index")

    table_data = _section_data(data, table, source)
    strings = _section_data(data, raw_sections[table["link"]], source)
    symbol_format = order + ("IIIBBH" if bits == 32 else "IBBHQQ")
    symbols = []
    for offset in range(0, len(table_data), table["entsize"]):
        values = struct.unpack_from(symbol_format, table_data, offset)
        if bits == 32:
            name_offset, address, size, info, _, section_index = values
        else:
            name_offset, info, _, section_index, address, size = values
        symbol_type = info & 0xF
        if section_index == 0 or section_index >= 0xFF00 or size == 0:
            continue
        if symbol_type in (3, 4) or section_index >= len(raw_sections):
            continue
        name = _string(strings, name_offset, source, "symbol")
        if not name:
            continue
        symbols.append(Symbol(
            name=name,
            address=address,
            size=size,
            section=sections[section_index - 1].name,
            kind=SYMBOL_KINDS.get(symbol_type, f"type_{symbol_type}"),
            binding=BINDINGS.get(info >> 4, f"bind_{info >> 4}"),
        ))
    return tuple(symbols)


def _section_data(data, section, source):
    if section["type"] == 8:
        return b""
    start = section["offset"]
    end = start + section["size"]
    if start > len(data) or end > len(data):
        raise ELFFormatError(f"{source}: section data lies outside the file")
    return data[start:end]


def _string(table, offset, source, owner):
    if offset >= len(table):
        raise ELFFormatError(f"{source}: {owner} string offset is outside its table")
    end = table.find(b"\0", offset)
    if end < 0:
        raise ELFFormatError(f"{source}: unterminated {owner} name")
    return table[offset:end].decode("utf-8", errors="replace")
