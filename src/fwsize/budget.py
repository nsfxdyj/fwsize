import re
from dataclasses import dataclass


class SizeError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Violation:
    resource: str
    actual: int
    limit: int

    @property
    def over_by(self):
        return self.actual - self.limit


def parse_size(text):
    match = re.fullmatch(r"([+-]?\d+)\s*(B|K|KiB|M|MiB)?", text.strip(), re.IGNORECASE)
    if not match:
        raise SizeError(f"invalid size: {text!r}; use bytes, K/KiB, or M/MiB")
    value = int(match.group(1))
    suffix = (match.group(2) or "B").lower()
    multiplier = {"b": 1, "k": 1024, "kib": 1024, "m": 1024 ** 2, "mib": 1024 ** 2}[suffix]
    return value * multiplier


def check_usage(firmware, flash=None, ram=None):
    return _check((("flash", firmware.flash_bytes, flash), ("ram", firmware.ram_bytes, ram)))


def check_growth(comparison, flash=None, ram=None):
    return _check((("flash", comparison.flash_delta, flash), ("ram", comparison.ram_delta, ram)))


def _check(values):
    return tuple(
        Violation(resource, actual, limit)
        for resource, actual, limit in values
        if limit is not None and actual > limit
    )
