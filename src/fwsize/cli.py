import argparse
import sys

from .budget import SizeError, check_growth, check_usage, parse_size
from .compare import compare
from .elf import ELFFormatError, load_elf
from .output import (
    comparison_dict,
    firmware_dict,
    format_bytes,
    render_diff,
    render_scan,
    write_json,
)
from .report import write_report


def build_parser():
    parser = argparse.ArgumentParser(
        prog="fwsize",
        description="Inspect ELF firmware footprint, compare builds, and enforce CI size budgets.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    scan = commands.add_parser("scan", help="report flash, RAM, sections, and symbols")
    scan.add_argument("elf", help="firmware ELF file")
    _report_arguments(scan)
    scan.set_defaults(handler=_scan)

    diff = commands.add_parser("diff", help="compare two ELF builds")
    diff.add_argument("old", help="baseline ELF file")
    diff.add_argument("new", help="new ELF file")
    _report_arguments(diff)
    diff.add_argument("--max-flash-delta", metavar="SIZE", help="maximum signed flash growth")
    diff.add_argument("--max-ram-delta", metavar="SIZE", help="maximum signed RAM growth")
    diff.set_defaults(handler=_diff)

    check = commands.add_parser("check", help="enforce absolute flash or RAM limits")
    check.add_argument("elf", help="firmware ELF file")
    check.add_argument("--flash", metavar="SIZE", help="maximum flash bytes")
    check.add_argument("--ram", metavar="SIZE", help="maximum RAM bytes")
    check.set_defaults(handler=_check)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (ELFFormatError, SizeError, OSError) as error:
        print(f"fwsize: {error}", file=sys.stderr)
        return 2


def _report_arguments(parser):
    parser.add_argument("--top", type=_non_negative, default=12, metavar="N", help="number of symbol rows (default: 12)")
    parser.add_argument("--json", metavar="PATH", help="write a versioned JSON report")
    parser.add_argument("--html", metavar="PATH", help="write a standalone HTML report")


def _non_negative(value):
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a non-negative integer") from error
    if number < 0:
        raise argparse.ArgumentTypeError("must be a non-negative integer")
    return number


def _scan(args):
    firmware = load_elf(args.elf)
    print(render_scan(firmware, args.top))
    payload = firmware_dict(firmware)
    if args.json:
        write_json(args.json, payload)
    if args.html:
        write_report(args.html, payload)
    return 0


def _diff(args):
    result = compare(load_elf(args.old), load_elf(args.new))
    print(render_diff(result, args.top))
    payload = comparison_dict(result)
    if args.json:
        write_json(args.json, payload)
    if args.html:
        write_report(args.html, payload)
    flash = parse_size(args.max_flash_delta) if args.max_flash_delta is not None else None
    ram = parse_size(args.max_ram_delta) if args.max_ram_delta is not None else None
    violations = check_growth(result, flash=flash, ram=ram)
    _print_violations(violations, growth=True)
    return int(bool(violations))


def _check(args):
    if args.flash is None and args.ram is None:
        print("fwsize: check requires at least one of --flash or --ram", file=sys.stderr)
        return 2
    flash = parse_size(args.flash) if args.flash is not None else None
    ram = parse_size(args.ram) if args.ram is not None else None
    firmware = load_elf(args.elf)
    print(
        f"{firmware.source}: flash {format_bytes(firmware.flash_bytes)}, "
        f"RAM {format_bytes(firmware.ram_bytes)}"
    )
    violations = check_usage(firmware, flash=flash, ram=ram)
    if not violations:
        print("within budget")
        return 0
    _print_violations(violations)
    return 1


def _print_violations(violations, growth=False):
    for item in violations:
        subject = f"{item.resource} growth" if growth else item.resource
        actual = format_bytes(item.actual, signed=growth)
        limit = format_bytes(item.limit, signed=growth)
        print(
            f"fwsize: {subject} {actual} exceeds {limit} (over by {format_bytes(item.over_by)})",
            file=sys.stderr,
        )


if __name__ == "__main__":
    raise SystemExit(main())
