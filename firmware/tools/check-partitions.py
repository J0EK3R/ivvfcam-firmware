#!/usr/bin/env python3
"""check-partitions.py - compare the SDK partition setup of a build with SPEC-010.

Two inputs are checked, both produced by the SDK during the build:
  * the partition CSV that was staged into the project (names and sizes), and
  * the generated table ``vnd_flash_new.c`` (resolved physical offsets and lengths).
Both must equal the table of SPEC-010 section 1 (SPEC-010-R001): seven partitions,
exact start/size, and no extra entry (in particular no "easyflash" split, R003).

Usage:  python3 -I check-partitions.py --csv FILE --vnd FILE
Exit code 0 = identical, 1 = deviation (every problem is printed).  Stdlib only.
"""
import argparse
import re
import sys

KIB = 1024

# SPEC-010 section 1: SDK csv name -> (SDK enum name in vnd_flash_new.c, start, length).
SPEC_TABLE = {
    "bootloader": ("BOOTLOADER", 0x000000, 0x011000),
    "app": ("APPLICATION", 0x011000, 0x1CB000),
    "app1": ("APPLICATION1", 0x1DC000, 0x077000),
    "download": ("OTA", 0x253000, 0x187000),
    "usr_config": ("USR_CONFIG", 0x3DA000, 0x024000),
    "rf_firmware": ("RF_FIRMWARE", 0x3FE000, 0x001000),
    "net_param": ("NET_PARAM", 0x3FF000, 0x001000),
}
# Sizes of the csv in KiB, as written by SPEC-010 section 1 / the SDK default.
SPEC_CSV_KIB = {"bootloader": 68, "app": 1836, "app1": 476, "download": 1564,
                "usr_config": 144, "rf_firmware": 4, "net_param": 4}
# Start of the SDK key/value store that must never be enabled (SPEC-010-R003).
EASYFLASH_START = 0x3FC000


def parse_csv(text):
    """Return [(name, size_kib)] from a partition CSV (comments and blanks skipped)."""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        cols = [c.strip() for c in line.split(",")]
        m = re.fullmatch(r"(\d+)K", cols[2])
        if len(cols) < 3 or not m:
            raise ValueError("unparsable partition line: %r" % line)
        rows.append((cols[0], int(m.group(1))))
    return rows


def parse_vnd(text):
    """Return {ENUM: (start, length)} from the generated bk_flash_partitions[] table."""
    out = {}
    pat = re.compile(r"\[BK_PARTITION_(?!MAX_USER)(\w+?)_USER\]\s*=\s*\{(.*?)\},", re.S)
    for m in pat.finditer(text):
        body = m.group(2)
        s = re.search(r"\.partition_start_addr\s*=\s*(0x[0-9a-fA-F]+|\d+)", body)
        n = re.search(r"\.partition_length\s*=\s*(0x[0-9a-fA-F]+|\d+)", body)
        if s and n:
            out[m.group(1)] = (int(s.group(1), 0), int(n.group(1), 0))
    return out


def check(csv_rows, vnd):
    """Return a list of problem strings (empty = table equals SPEC-010)."""
    problems = []
    names = [n for n, _ in csv_rows]
    for n in names:
        if n not in SPEC_TABLE:
            problems.append("csv: partition %r is not in SPEC-010 (easyflash split?)" % n)
    for n, size in SPEC_CSV_KIB.items():
        got = dict(csv_rows).get(n)
        if got != size:
            problems.append("csv: %s is %s KiB, SPEC-010 says %d KiB" % (n, got, size))
    if len(csv_rows) != len(SPEC_TABLE):
        problems.append("csv: %d partitions, SPEC-010 has %d" % (len(csv_rows), len(SPEC_TABLE)))
    expected = {enum: (start, length) for enum, start, length in SPEC_TABLE.values()}
    for enum, (start, length) in expected.items():
        if vnd.get(enum) != (start, length):
            problems.append("vnd: %s = %s, SPEC-010 says (0x%x, 0x%x)" % (
                enum, tuple(hex(v) for v in vnd[enum]) if enum in vnd else None, start, length))
    for enum in vnd:
        if enum not in expected:
            problems.append("vnd: extra partition %s" % enum)
    for enum, (start, length) in vnd.items():
        if start <= EASYFLASH_START < start + length and enum != "USR_CONFIG":
            problems.append("vnd: %s covers 0x%x" % (enum, EASYFLASH_START))
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--csv", required=True)
    p.add_argument("--vnd", required=True)
    a = p.parse_args(argv)
    with open(a.csv, encoding="utf-8") as f:
        rows = parse_csv(f.read())
    with open(a.vnd, encoding="utf-8") as f:
        vnd = parse_vnd(f.read())
    problems = check(rows, vnd)
    for pr in problems:
        print("FAIL", pr)
    if not problems:
        print("OK   partition table equals SPEC-010 section 1 (%d partitions)" % len(rows))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
