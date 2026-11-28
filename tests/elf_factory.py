import struct


SECTION_SIZES = {
    ".text": 0x100,
    ".rodata": 0x40,
    ".data": 0x20,
    ".bss": 0x80,
    ".debug_info": 0x10,
}


def build_elf(bits=64, endian="little", stripped=False, dynamic=False, sizes=None):
    sizes = {**SECTION_SIZES, **(sizes or {})}
    byte_order = "<" if endian == "little" else ">"
    elf_class = 1 if bits == 32 else 2
    data_encoding = 1 if endian == "little" else 2
    ident = b"\x7fELF" + bytes((elf_class, data_encoding, 1, 0)) + bytes(8)

    names = [".text", ".rodata", ".data", ".bss", ".debug_info"]
    if not stripped:
        names.extend((".dynsym" if dynamic else ".symtab", ".dynstr" if dynamic else ".strtab"))
    names.append(".shstrtab")
    shstrtab = _string_table(names)
    strtab = _string_table(("main", "buffer", "missing", "fixture.c"))

    section_types = {
        ".text": 1,
        ".rodata": 1,
        ".data": 1,
        ".bss": 8,
        ".debug_info": 1,
        ".symtab": 2,
        ".dynsym": 11,
        ".strtab": 3,
        ".dynstr": 3,
        ".shstrtab": 3,
    }
    section_flags = {
        ".text": 0x6,
        ".rodata": 0x2,
        ".data": 0x3,
        ".bss": 0x3,
        ".debug_info": 0,
        ".symtab": 0,
        ".dynsym": 2,
        ".strtab": 0,
        ".dynstr": 2,
        ".shstrtab": 0,
    }

    records = [{"name": "", "type": 0, "flags": 0, "address": 0, "offset": 0, "size": 0, "link": 0, "info": 0, "align": 0, "entsize": 0, "nobits": False}]
    for name in names:
        records.append({
            "name": name,
            "type": section_types[name],
            "flags": section_flags[name],
            "address": {"text": 0x08000000, ".rodata": 0x08000100, ".data": 0x20000000, ".bss": 0x20000020}.get(name, 0) if name.startswith(".") else 0,
            "link": 0,
            "info": 0,
            "align": 4,
            "entsize": 0,
            "nobits": name == ".bss",
        })

    if not stripped:
        symtab_name = ".dynsym" if dynamic else ".symtab"
        strtab_name = ".dynstr" if dynamic else ".strtab"
        symtab_index = names.index(symtab_name) + 1
        strtab_index = names.index(strtab_name) + 1
        records[symtab_index]["link"] = strtab_index
        records[symtab_index]["entsize"] = 16 if bits == 32 else 24

    ehsize = 52 if bits == 32 else 64
    shentsize = 40 if bits == 32 else 64
    blob = bytearray(ehsize)
    contents = {"": b""}
    for name in names:
        if name == ".shstrtab":
            contents[name] = shstrtab
        elif name in (".strtab", ".dynstr"):
            contents[name] = strtab
        elif name in (".symtab", ".dynsym"):
            contents[name] = _symbols(bits, byte_order, strtab)
        elif name == ".bss":
            contents[name] = b""
        else:
            contents[name] = bytes((index % 251 for index in range(sizes[name])))

    for index, name in enumerate(names, start=1):
        record = records[index]
        record["offset"] = len(blob)
        record["size"] = sizes.get(name, len(contents[name]))
        if name in (".symtab", ".dynsym", ".strtab", ".dynstr", ".shstrtab"):
            record["size"] = len(contents[name])
        if not record["nobits"]:
            blob.extend(contents[name])

    while len(blob) % (8 if bits == 64 else 4):
        blob.append(0)
    shoff = len(blob)
    for record in records:
        record["name_offset"] = 0 if not record["name"] else _string_offset(shstrtab, record["name"])
        blob.extend(_section_header(bits, byte_order, record))

    shstrndx = len(records) - 1
    if bits == 32:
        header = struct.pack(byte_order + "HHIIIIIHHHHHH", 2, 40, 1, 0, 0, shoff, 0, ehsize, 0, 0, shentsize, len(records), shstrndx)
    else:
        header = struct.pack(byte_order + "HHIQQQIHHHHHH", 2, 40, 1, 0, 0, shoff, 0, ehsize, 0, 0, shentsize, len(records), shstrndx)
    blob[:ehsize] = ident + header
    return bytes(blob)


def _string_table(names):
    result = bytearray(b"\0")
    for name in names:
        result.extend(name.encode())
        result.append(0)
    return bytes(result)


def _string_offset(table, value):
    return table.index(value.encode() + b"\0")


def _symbols(bits, byte_order, strings):
    values = (
        (0, 0, 0, 0, 0),
        ("main", 0x08000000, 48, 0x12, 1),
        ("buffer", 0x20000000, 16, 0x11, 3),
        ("missing", 0, 64, 0x12, 0),
        ("fixture.c", 0, 128, 0x04, 0xFFF1),
    )
    result = bytearray()
    for name, address, size, info, section in values:
        name_offset = 0 if not name else _string_offset(strings, name)
        if bits == 32:
            result.extend(struct.pack(byte_order + "IIIBBH", name_offset, address, size, info, 0, section))
        else:
            result.extend(struct.pack(byte_order + "IBBHQQ", name_offset, info, 0, section, address, size))
    return bytes(result)


def _section_header(bits, byte_order, record):
    values = (
        record["name_offset"], record["type"], record["flags"], record["address"],
        record["offset"], record["size"], record["link"], record["info"], record["align"], record["entsize"],
    )
    return struct.pack(byte_order + ("IIIIIIIIII" if bits == 32 else "IIQQQQIIQQ"), *values)
