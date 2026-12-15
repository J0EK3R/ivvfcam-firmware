#!/usr/bin/env python3
"""pack-rbl.py - STUB of the RBL update-image packer (SPEC-007).

Run with ``python3 -I`` (isolated mode). Nothing is implemented yet; every
function raises NotImplementedError. No firmware body is ever embedded here.

Intended pipeline (SPEC-007-R001..R004):
  1. gzip-compress the raw application binary.
  2. Pad the gzip stream with PKCS#7 to a multiple of 16 bytes.
  3. Encrypt with AES-256-CBC using the documented fixed packager key and IV
     (see SPEC-007-R004; the values are defined there, not duplicated here).
  4. Build the 96-byte RBL header: algorithm 0x0102, name, version, raw_size,
     pkg_size, header CRC-32 (computed with magic ``RBL\\0``), body CRC-32 and
     FNV-1a-32 of the raw image. The exact byte offsets are an open question
     (questions/Q-0006).
  5. Write header + body to the output path.
"""

import argparse
import sys


def compress_body(raw: bytes) -> bytes:
    """Return the gzip-compressed form of ``raw`` (SPEC-007-R002)."""
    raise NotImplementedError("gzip step not implemented")


def encrypt_body(gz: bytes) -> bytes:
    """PKCS#7-pad and AES-256-CBC encrypt ``gz`` (SPEC-007-R002/R004)."""
    raise NotImplementedError("AES step not implemented")


def build_header(raw: bytes, body: bytes, name: str, version: int) -> bytes:
    """Return the 96-byte RBL header for the given image (SPEC-007-R001)."""
    raise NotImplementedError("header step not implemented")


def pack(raw: bytes, name: str, version: int) -> bytes:
    """Run the whole pipeline and return the finished RBL image."""
    raise NotImplementedError("pack pipeline not implemented")


def main(argv=None) -> int:
    """Parse arguments, then report that the packer is not implemented yet."""
    parser = argparse.ArgumentParser(description="RBL packer (stub)")
    parser.add_argument("input", help="raw application binary")
    parser.add_argument("output", help="output RBL image (under out/)")
    parser.add_argument("--name", default="app", help="image name field")
    parser.add_argument("--version", type=int, default=0, help="version counter")
    parser.parse_args(argv)
    print("pack-rbl.py: not yet implemented (skeleton only)", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
