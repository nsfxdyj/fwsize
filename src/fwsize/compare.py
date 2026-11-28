from collections import defaultdict
from dataclasses import dataclass

from .model import Firmware


@dataclass(frozen=True, slots=True)
class SymbolChange:
    name: str
    section: str
    kind: str
    old_size: int
    new_size: int

    @property
    def delta(self):
        return self.new_size - self.old_size

    @property
    def status(self):
        if self.old_size == 0:
            return "added"
        if self.new_size == 0:
            return "removed"
        return "changed"


@dataclass(frozen=True, slots=True)
class SectionChange:
    name: str
    old_size: int
    new_size: int

    @property
    def delta(self):
        return self.new_size - self.old_size

    @property
    def status(self):
        if self.old_size == 0:
            return "added"
        if self.new_size == 0:
            return "removed"
        return "changed"


@dataclass(frozen=True, slots=True)
class Comparison:
    old: Firmware
    new: Firmware
    sections: tuple[SectionChange, ...]
    symbols: tuple[SymbolChange, ...]

    @property
    def flash_delta(self):
        return self.new.flash_bytes - self.old.flash_bytes

    @property
    def ram_delta(self):
        return self.new.ram_bytes - self.old.ram_bytes


def compare(old, new):
    sections = _compare_sections(old, new)
    symbols = _compare_symbols(old, new)
    return Comparison(old, new, sections, symbols)


def _compare_symbols(old, new):
    old_sizes = _symbol_sizes(old)
    new_sizes = _symbol_sizes(new)
    changes = []
    for identity in sorted(old_sizes.keys() | new_sizes.keys()):
        old_size = old_sizes.get(identity, 0)
        new_size = new_sizes.get(identity, 0)
        if old_size == new_size:
            continue
        name, kind, section = identity
        changes.append(SymbolChange(name, section, kind, old_size, new_size))
    return tuple(sorted(changes, key=lambda item: (-abs(item.delta), item.name, item.section)))


def _symbol_sizes(firmware):
    sizes = defaultdict(int)
    for symbol in firmware.symbols:
        sizes[symbol.identity] += symbol.size
    return sizes


def _compare_sections(old, new):
    old_sizes = _section_sizes(old)
    new_sizes = _section_sizes(new)
    changes = []
    for name in sorted(old_sizes.keys() | new_sizes.keys()):
        old_size = old_sizes.get(name, 0)
        new_size = new_sizes.get(name, 0)
        if old_size != new_size:
            changes.append(SectionChange(name, old_size, new_size))
    return tuple(sorted(changes, key=lambda item: (-abs(item.delta), item.name)))


def _section_sizes(firmware):
    sizes = defaultdict(int)
    for section in firmware.sections:
        sizes[section.name] += section.size
    return sizes
