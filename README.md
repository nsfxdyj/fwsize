# fwsize

A dependency-free ELF size analyzer for embedded firmware.

`fwsize` answers two questions that a bare `size` command cannot: which sections and symbols are responsible for a build's footprint, and what changed between two builds. It reads ELF files directly, so neither binutils nor a cross-compiler needs to be installed on the reporting machine.

## Features

- ELF32 and ELF64, little- or big-endian
- Flash and RAM accounting from section flags
- Static symbols, with dynamic symbols as a fallback
- Build diffs for added, removed, and resized symbols
- Absolute budgets and per-build growth limits for CI
- Versioned JSON for automation
- Standalone HTML reports with search, sorting, and size bars; no CDN or server
- Python 3.11+ and no runtime dependencies

## Install

From a checkout:

```sh
python -m pip install .
fwsize --help
```

For development without installing:

```sh
PYTHONPATH=src python -m fwsize --help     # Linux / macOS / Git Bash
```

## Scan one build

```sh
fwsize scan build/firmware.elf
fwsize scan build/firmware.elf --top 30 --json out/size.json --html out/size.html
```

The terminal report shows allocated sections and the largest sized symbols. The HTML report contains the full symbol table, not only the terminal's top rows.

```text
flash: 86.4 KiB
ram:   21.8 KiB

SECTION  SIZE     TYPE      FLAGS
.text    62.1 KiB PROGBITS  ro
.rodata  18.0 KiB PROGBITS  ro
.data    6.3 KiB  PROGBITS  rw
.bss     15.5 KiB NOBITS    rw
```

## Compare two builds

Keep the baseline ELF from the previous build and compare it with the new one:

```sh
fwsize diff build/baseline.elf build/firmware.elf
fwsize diff build/baseline.elf build/firmware.elf \
  --html out/size-diff.html \
  --max-flash-delta 1K \
  --max-ram-delta 128
```

A growth limit is an upper bound on the signed delta. `--max-flash-delta 0` permits shrinkage but rejects growth. A negative limit such as `-1K` requires a reduction of at least 1 KiB. RAM uses the same rule.

Symbols are matched by name, type, and section. Multiple local symbols with the same identity are added together. A function moving to a different section appears as a removal and an addition, which makes section-placement changes visible rather than hiding them under the same name.

## Enforce absolute budgets

```sh
fwsize check build/firmware.elf --flash 256K --ram 64K
```

`K` and `KiB` mean 1024 bytes; `M` and `MiB` mean 1024² bytes. At least one limit is required. Usage equal to the limit passes.

Exit status:

| Status | Meaning |
|---|---|
| 0 | Report generated or all budgets passed |
| 1 | A valid report exceeded a budget |
| 2 | Invalid arguments, malformed ELF, or file I/O error |

## GitHub Actions

```yaml
- name: Install fwsize
  run: python -m pip install .

- name: Build firmware
  run: make

- name: Check firmware footprint
  run: fwsize check build/firmware.elf --flash 256K --ram 64K
```

To gate growth, archive a baseline ELF from the main branch, download it in the pull-request job, and pass it to `fwsize diff`. `examples/budgets.sh` shows both checks.

## Accounting rules

The totals deliberately use ELF metadata rather than host utilities:

- **Flash** is the sum of allocated (`SHF_ALLOC`) sections except `NOBITS`.
- **RAM** is the sum of allocated, writable (`SHF_WRITE`) sections, including `NOBITS`.
- Initialized writable data normally contributes to both: its initializer occupies flash and its runtime storage occupies RAM.
- Non-allocated debug sections do not consume device memory and are excluded from both totals.

Linker scripts can give external flash, retained memory, or Harvard architectures different costs. Treat these totals as the conventional default and compare them with the project's actual memory map.

A stripped ELF still gets a complete section report. Symbol rankings come from `.symtab` when present, otherwise `.dynsym`. Undefined, absolute, file, section, and zero-sized symbols are excluded. DWARF source attribution and linker-map parsing are outside the current scope.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

The tests construct ELF32/ELF64 fixtures directly in Python, including both byte orders, so the suite does not need GCC or binutils. CLI tests run real subprocesses and check report files and exit statuses.

## License

MIT
