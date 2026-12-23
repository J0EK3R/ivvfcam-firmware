#!/usr/bin/env python3
"""blocks.py - logical image <-> 34-byte CRC blocks (SPEC-010 section 2).

Flash code is stored as 34-byte blocks: 32 bytes of data followed by a 2-byte
CRC-16 (poly 0x8005, init 0xFFFF, no reflection, no final xor; check value of
"123456789" is 0xFEE8).  Logical (CPU) address = physical * 32 / 34.

The stored byte order of the CRC is pinned by build.sh against the SDK's own
output (SPEC-010 lists it as TBD); the module constant CRC_BYTE_ORDER holds the
result.  Run with ``python3 -I``; stdlib only.
"""

DATA = 32          # payload bytes per block
BLOCK = 34         # payload + CRC
CRC_BYTE_ORDER = "big"   # pinned from the SDK build output (see sdk.lock notes)


class BlockError(Exception):
    """Raised for malformed or corrupt block images."""


def crc16(data: bytes, init: int = 0xFFFF) -> int:
    """CRC-16, polynomial 0x8005, MSB first (CRC-16/UMTS)."""
    crc = init
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x8005) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def to_blocks(raw: bytes, order: str = None) -> bytes:
    """Pad ``raw`` with 0xFF to a multiple of 32 and append a CRC per block."""
    order = order or CRC_BYTE_ORDER
    if len(raw) % DATA:
        raw = raw + b"\xFF" * (DATA - len(raw) % DATA)
    out = bytearray()
    for i in range(0, len(raw), DATA):
        blk = raw[i:i + DATA]
        out += blk + crc16(blk).to_bytes(2, order)
    return bytes(out)


def from_blocks(phys: bytes, order: str = None, check: bool = True) -> bytes:
    """Strip the CRCs; raises BlockError on a bad length or CRC."""
    order = order or CRC_BYTE_ORDER
    if len(phys) % BLOCK:
        raise BlockError("length %d is not a multiple of 34" % len(phys))
    out = bytearray()
    for i in range(0, len(phys), BLOCK):
        blk = phys[i:i + DATA]
        if check and int.from_bytes(phys[i + DATA:i + BLOCK], order) != crc16(blk):
            raise BlockError("CRC mismatch in block at physical offset 0x%x" % i)
        out += blk
    return bytes(out)


def verify_blocks(phys: bytes, order: str = None) -> bool:
    """True if every block has a valid CRC."""
    try:
        from_blocks(phys, order)
        return True
    except BlockError:
        return False


def logical_to_physical(addr: int) -> int:
    """Map a logical CPU address to the physical flash offset (x34/32)."""
    return addr * BLOCK // DATA


def physical_to_logical(addr: int) -> int:
    """Map a physical flash offset to the logical CPU address (x32/34)."""
    return addr * DATA // BLOCK
