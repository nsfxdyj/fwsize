import json
from pathlib import Path


def format_bytes(value, signed=False):
    if value == 0:
        return "0 B"
    prefix = "+" if signed and value > 0 else ""
    magnitude = abs(value)
    if magnitude < 1024:
        return f"{prefix}{value} B"
    units = ("KiB", "MiB", "GiB", "TiB")
    scaled = float(value)
    unit = units[0]
    for unit in units:
        scaled /= 1024
        if abs(scaled) < 1024:
            break
    return f"{prefix}{scaled:.1f} {unit}"


def firmware_dict(firmware):
    return {"schema": 1, "kind": "scan", "firmware": _firmware_record(firmware)}


def comparison_dict(comparison):
    return {
        "schema": 1,
        "kind": "diff",
        "old": _firmware_summary(comparison.old),
        "new": _firmware_summary(comparison.new),
        "flash_delta": comparison.flash_delta,
        "ram_delta": comparison.ram_delta,
        "sections": [
            {
                "name": item.name,
                "old_size": item.old_size,
                "new_size": item.new_size,
                "delta": item.delta,
                "status": item.status,
            }
            for item in comparison.sections
        ],
        "symbols": [
            {
                "name": item.name,
                "section": item.section,
                "kind": item.kind,
                "old_size": item.old_size,
                "new_size": item.new_size,
                "delta": item.delta,
                "status": item.status,
            }
            for item in comparison.symbols
        ],
    }


def write_json(path, payload):
    Path(path).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def render_scan(firmware, top=12):
    lines = [
        f"{firmware.source} — ELF{firmware.bits} {firmware.byte_order}-endian, machine {firmware.machine}",
        f"flash: {format_bytes(firmware.flash_bytes)}",
        f"ram:   {format_bytes(firmware.ram_bytes)}",
        "",
        "Allocated sections",
    ]
    sections = sorted(
        (section for section in firmware.sections if section.allocated),
        key=lambda section: (-section.size, section.name),
    )
    rows = [
        (section.name, format_bytes(section.size), section.kind, "rw" if section.writable else "ro")
        for section in sections
    ]
    lines.extend(_table(("SECTION", "SIZE", "TYPE", "FLAGS"), rows or [("(none)", "", "", "")]))
    lines.extend(("", f"Largest symbols (top {top})"))
    symbols = sorted(firmware.symbols, key=lambda symbol: (-symbol.size, symbol.name))[:top]
    rows = [
        (symbol.name, format_bytes(symbol.size), symbol.section, symbol.kind, symbol.binding)
        for symbol in symbols
    ]
    lines.extend(_table(
        ("SYMBOL", "SIZE", "SECTION", "TYPE", "BINDING"),
        rows or [("(no sized symbols; file may be stripped)", "", "", "", "")],
    ))
    return "\n".join(lines)


def render_diff(comparison, top=12):
    lines = [
        f"{comparison.old.source} -> {comparison.new.source}",
        f"flash: {format_bytes(comparison.old.flash_bytes)} -> {format_bytes(comparison.new.flash_bytes)} "
        f"({format_bytes(comparison.flash_delta, signed=True)})",
        f"ram:   {format_bytes(comparison.old.ram_bytes)} -> {format_bytes(comparison.new.ram_bytes)} "
        f"({format_bytes(comparison.ram_delta, signed=True)})",
        "",
        "Changed sections",
    ]
    rows = [
        (item.name, format_bytes(item.old_size), format_bytes(item.new_size), format_bytes(item.delta, signed=True))
        for item in comparison.sections
    ]
    lines.extend(_table(("SECTION", "OLD", "NEW", "DELTA"), rows or [("(none)", "", "", "")]))
    lines.extend(("", f"Changed symbols (top {top} by absolute delta)"))
    rows = [
        (
            item.name,
            item.section,
            item.status,
            format_bytes(item.old_size),
            format_bytes(item.new_size),
            format_bytes(item.delta, signed=True),
        )
        for item in comparison.symbols[:top]
    ]
    lines.extend(_table(
        ("SYMBOL", "SECTION", "STATUS", "OLD", "NEW", "DELTA"),
        rows or [("(none)", "", "", "", "", "")],
    ))
    return "\n".join(lines)


def _firmware_summary(firmware):
    return {
        "source": firmware.source,
        "bits": firmware.bits,
        "byte_order": firmware.byte_order,
        "machine": firmware.machine,
        "flash_bytes": firmware.flash_bytes,
        "ram_bytes": firmware.ram_bytes,
    }


def _firmware_record(firmware):
    result = _firmware_summary(firmware)
    result["sections"] = [
        {
            "index": section.index,
            "name": section.name,
            "kind": section.kind,
            "flags": section.flags,
            "address": section.address,
            "offset": section.offset,
            "size": section.size,
            "allocated": section.allocated,
            "writable": section.writable,
        }
        for section in firmware.sections
    ]
    result["symbols"] = [
        {
            "name": symbol.name,
            "address": symbol.address,
            "size": symbol.size,
            "section": symbol.section,
            "kind": symbol.kind,
            "binding": symbol.binding,
        }
        for symbol in sorted(firmware.symbols, key=lambda item: (-item.size, item.name, item.section))
    ]
    return result


def _table(headers, rows):
    all_rows = [headers, *rows]
    widths = [max(len(str(row[index])) for row in all_rows) for index in range(len(headers))]
    lines = []
    for index, row in enumerate(all_rows):
        lines.append("  ".join(str(value).ljust(widths[column]) for column, value in enumerate(row)).rstrip())
        if index == 0:
            lines.append("  ".join("-" * width for width in widths))
    return lines
