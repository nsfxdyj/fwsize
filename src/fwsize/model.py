from dataclasses import dataclass


SHF_WRITE = 0x1
SHF_ALLOC = 0x2


@dataclass(frozen=True, slots=True)
class Section:
    index: int
    name: str
    kind: str
    flags: int
    address: int
    offset: int
    size: int

    @property
    def allocated(self):
        return bool(self.flags & SHF_ALLOC)

    @property
    def writable(self):
        return bool(self.flags & SHF_WRITE)


@dataclass(frozen=True, slots=True)
class Symbol:
    name: str
    address: int
    size: int
    section: str
    kind: str
    binding: str

    @property
    def identity(self):
        return self.name, self.kind, self.section


@dataclass(frozen=True, slots=True)
class Firmware:
    source: str
    bits: int
    byte_order: str
    machine: int
    sections: tuple[Section, ...]
    symbols: tuple[Symbol, ...]

    @property
    def flash_bytes(self):
        return sum(
            section.size
            for section in self.sections
            if section.allocated and section.kind != "NOBITS"
        )

    @property
    def ram_bytes(self):
        return sum(
            section.size
            for section in self.sections
            if section.allocated and section.writable
        )
