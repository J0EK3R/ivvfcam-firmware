#!/usr/bin/env python3
"""make-wired.py - cut the wired-flash image of the CPU0 application out of the SDK output.

The SDK packaging step writes ``all-app.bin``: bootloader at physical 0, CPU0 application at
physical 0x011000 and the CPU1 companion at 0x1DC000, all in the 34-byte CRC block format.
For this camera only the CPU0 application range may be written (SPEC-010-R002/R006: the
reference bootloader stays, CPU1 is not touched).  This tool

  1. re-derives the CRC block form from the raw logical image with blocks.py (own code),
  2. asserts it is byte-identical to the SDK's bytes at physical 0x011000 (this pins the CRC-16
     byte order, SPEC-010 "TBD"),
  3. writes exactly that range to FLASH_OUT and a ``flash-layout.txt`` describing it.

Usage: python3 -I make-wired.py RAW ALL_APP FLASH_OUT LAYOUT_OUT --image NAME
Exit 0 on success; any mismatch is an error (no output written).  Stdlib only.
"""
import argparse
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP_PHYS = 0x011000          # SPEC-010 section 1: start of the app partition
APP_END = 0x1DC000           # SPEC-010 section 1: end of the app partition (CPU0 only)
PROTECTED = [(0x000000, 0x010FFF, "bootloader"),
             (0x3DA000, 0x3FFFFF, "user data, RF calibration, network info")]


def load_blocks():
    """Import blocks.py from this directory (module file has no package)."""
    spec = importlib.util.spec_from_file_location("blocks", os.path.join(HERE, "blocks.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def layout_text(image, length):
    """Return the text of flash-layout.txt (key = value lines, parsed by check-image.py)."""
    end = APP_PHYS + length
    lines = ["image = %s" % image,
             "partition = app",
             "flash_start = 0x%06X" % APP_PHYS,
             "flash_length = 0x%X" % length,
             "flash_end_exclusive = 0x%06X" % end,
             "app_partition_end_exclusive = 0x%06X" % APP_END,
             "logical_start = 0x010000",
             "cpu1_included = no"]
    lines += ["protected = 0x%06X-0x%06X %s" % p for p in PROTECTED]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("raw")
    p.add_argument("all_app")
    p.add_argument("flash_out")
    p.add_argument("layout_out")
    p.add_argument("--image", required=True)
    a = p.parse_args(argv)
    blocks = load_blocks()
    raw = open(a.raw, "rb").read()
    ours = blocks.to_blocks(raw)
    sdk_all = open(a.all_app, "rb").read()
    theirs = sdk_all[APP_PHYS:APP_PHYS + len(ours)]
    if ours != theirs:
        first = next((i for i in range(min(len(ours), len(theirs))) if ours[i] != theirs[i]), None)
        print("FAIL own CRC blocks differ from the SDK output (first difference at offset %s)" % first)
        return 1
    if APP_PHYS + len(ours) > APP_END:
        print("FAIL application does not fit the app partition")
        return 1
    with open(a.flash_out, "wb") as f:
        f.write(ours)
    with open(a.layout_out, "w", encoding="utf-8") as f:
        f.write(layout_text(a.image, len(ours)))
    print("OK   wired image %d bytes at physical 0x%06X (CRC byte order %r matches the SDK)"
          % (len(ours), APP_PHYS, blocks.CRC_BYTE_ORDER))
    return 0


if __name__ == "__main__":
    sys.exit(main())
