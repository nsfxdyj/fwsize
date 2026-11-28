#!/usr/bin/env sh
set -eu

FIRMWARE=${FIRMWARE:-build/firmware.elf}
BASELINE=${BASELINE:-build/baseline.elf}
FLASH_LIMIT=${FLASH_LIMIT:-256K}
RAM_LIMIT=${RAM_LIMIT:-64K}

fwsize check "$FIRMWARE" --flash "$FLASH_LIMIT" --ram "$RAM_LIMIT"

if [ -f "$BASELINE" ]; then
    fwsize diff "$BASELINE" "$FIRMWARE" \
        --max-flash-delta "${MAX_FLASH_DELTA:-1K}" \
        --max-ram-delta "${MAX_RAM_DELTA:-128}"
else
    printf '%s\n' "No baseline at $BASELINE; skipping growth check" >&2
fi
