#!/usr/bin/env python3
"""pack-rbl.py - RBL update-package packer and verifier (SPEC-007).

Run with ``python3 -I`` (isolated mode, stdlib only).

Sub-commands::

    pack   RAW OUT [--name app] [--version 2] [--sn ...] [--timestamp N]
                   [--sd | --canonical] [--cpu0-only]
    verify FILE [--raw-out PATH]
    unpack FILE OUT

Pipeline (SPEC-007-R001/R002/R004/R018): raw -> gzip (fixed 10-byte header,
raw deflate level 6, CRC-32 + ISIZE trailer) -> PKCS#7 -> AES-256-CBC with the
fixed packager key/IV -> 96-byte header + body.  The AES implementation is a
small table based pure-Python one so that no third-party package is needed.
"""

import argparse
import os
import struct
import subprocess
import sys
import zlib

# ---------------------------------------------------------------------------
# Constants from SPEC-007 (cited by id)
# ---------------------------------------------------------------------------
KEY = b"0123456789ABCDEF0123456789ABCDEF"   # SPEC-007-R004, AES-256 key
IV = b"0123456789ABCDEF"                     # SPEC-007-R004, CBC IV
MAGIC_CANON = b"RBL\x00"                     # canonical leading word
MAGIC_SD = bytes([0x20, 0x20, 0x80, 0x0C])   # SPEC-007-R017 SD-path leading word
ALGO = 0x0102                                # AES-256 + gzip
HEADER_SIZE = 96                             # SPEC-007 section 1a
GZIP_HEADER = bytes.fromhex("1f8b0800000000000400")  # SPEC-007-R018
MAX_PACKAGE = 0x187000                       # SPEC-007-R021 download partition
MAX_RAW = 0x220000                           # SPEC-007-R020 with CPU1
MAX_RAW_CPU0 = 0x1B0000                      # SPEC-007-R020 CPU0 only
DEFAULT_SN = "00010203040506070809"          # SPEC-007-R019


class RblError(Exception):
    """Raised when a package fails a verification step."""


# ---------------------------------------------------------------------------
# Checksums (SPEC-007-R016)
# ---------------------------------------------------------------------------
def crc32(data: bytes) -> int:
    """Standard reflected CRC-32 (zlib)."""
    return zlib.crc32(data) & 0xFFFFFFFF


def fnv1a32(data: bytes) -> int:
    """FNV-1a-32 (basis 0x811c9dc5, prime 0x01000193)."""
    h = 0x811C9DC5
    for b in data:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


# ---------------------------------------------------------------------------
# Minimal AES (FIPS-197), generated tables, CBC mode
# ---------------------------------------------------------------------------
def _build_sbox():
    """Compute the AES S-box and its inverse from the GF(2^8) inverse."""
    sbox = [0] * 256
    p = q = 1
    while True:
        # multiply p by 3 in GF(2^8)
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        # divide q by 3 (multiply by 0xf6)
        q ^= (q << 1) & 0xFF
        q ^= (q << 2) & 0xFF
        q ^= (q << 4) & 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q ^ ((q << 1 | q >> 7) & 0xFF) ^ ((q << 2 | q >> 6) & 0xFF) \
            ^ ((q << 3 | q >> 5) & 0xFF) ^ ((q << 4 | q >> 4) & 0xFF)
        sbox[p] = (x ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    inv = [0] * 256
    for i, v in enumerate(sbox):
        inv[v] = i
    return sbox, inv


_SBOX, _INV_SBOX = _build_sbox()


def _xtime(a: int) -> int:
    """Multiply by x in GF(2^8)."""
    a <<= 1
    return (a ^ 0x11B) & 0xFF if a & 0x100 else a


def _gmul(a: int, b: int) -> int:
    """General GF(2^8) multiplication."""
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r


_MUL = {k: [_gmul(i, k) for i in range(256)] for k in (2, 3, 9, 11, 13, 14)}


def _expand_key(key: bytes):
    """AES key schedule; returns a list of 16-byte round keys (Nr+1 of them)."""
    nk = len(key) // 4
    nr = nk + 6
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= rcon
            rcon = _xtime(rcon)
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [bytes(sum(w[4 * r:4 * r + 4], [])) for r in range(nr + 1)]


def _encrypt_block(rk, block: bytes) -> bytes:
    """Encrypt one 16-byte block (state is column-major as in the spec)."""
    s = [b ^ k for b, k in zip(block, rk[0])]
    for r in range(1, len(rk)):
        s = [_SBOX[b] for b in s]
        # ShiftRows: byte at row i, column c comes from column (c+i) mod 4
        s = [s[(4 * ((c + i) % 4)) + i] for c in range(4) for i in range(4)]
        if r != len(rk) - 1:
            m2, m3 = _MUL[2], _MUL[3]
            t = []
            for c in range(4):
                a0, a1, a2, a3 = s[4 * c:4 * c + 4]
                t += [m2[a0] ^ m3[a1] ^ a2 ^ a3, a0 ^ m2[a1] ^ m3[a2] ^ a3,
                      a0 ^ a1 ^ m2[a2] ^ m3[a3], m3[a0] ^ a1 ^ a2 ^ m2[a3]]
            s = t
        s = [b ^ k for b, k in zip(s, rk[r])]
    return bytes(s)


def _decrypt_block(rk, block: bytes) -> bytes:
    """Decrypt one 16-byte block."""
    n = len(rk) - 1
    s = [b ^ k for b, k in zip(block, rk[n])]
    for r in range(n - 1, -1, -1):
        # InvShiftRows: column (c+i) mod 4 receives the byte of column c
        t = [0] * 16
        for c in range(4):
            for i in range(4):
                t[4 * ((c + i) % 4) + i] = s[4 * c + i]
        s = [_INV_SBOX[b] for b in t]
        s = [b ^ k for b, k in zip(s, rk[r])]
        if r != 0:
            m9, m11, m13, m14 = _MUL[9], _MUL[11], _MUL[13], _MUL[14]
            t = []
            for c in range(4):
                a0, a1, a2, a3 = s[4 * c:4 * c + 4]
                t += [m14[a0] ^ m11[a1] ^ m13[a2] ^ m9[a3],
                      m9[a0] ^ m14[a1] ^ m11[a2] ^ m13[a3],
                      m13[a0] ^ m9[a1] ^ m14[a2] ^ m11[a3],
                      m11[a0] ^ m13[a1] ^ m9[a2] ^ m14[a3]]
            s = t
    return bytes(s)


def aes_cbc_encrypt(data: bytes, key: bytes = KEY, iv: bytes = IV) -> bytes:
    """AES-CBC encrypt ``data`` (length must be a multiple of 16, no padding)."""
    rk = _expand_key(key)
    out, prev = bytearray(), iv
    for i in range(0, len(data), 16):
        blk = bytes(a ^ b for a, b in zip(data[i:i + 16], prev))
        prev = _encrypt_block(rk, blk)
        out += prev
    return bytes(out)


def aes_cbc_decrypt(data: bytes, key: bytes = KEY, iv: bytes = IV) -> bytes:
    """AES-CBC decrypt ``data`` (multiple of 16 bytes, no unpadding)."""
    rk = _expand_key(key)
    out, prev = bytearray(), iv
    for i in range(0, len(data), 16):
        blk = data[i:i + 16]
        out += bytes(a ^ b for a, b in zip(_decrypt_block(rk, blk), prev))
        prev = blk
    return bytes(out)


# ---------------------------------------------------------------------------
# gzip + PKCS#7 (SPEC-007-R002, R018)
# ---------------------------------------------------------------------------
def gzip_member(raw: bytes) -> bytes:
    """Fixed 10-byte header + raw deflate (level 6) + CRC-32 + ISIZE."""
    co = zlib.compressobj(6, zlib.DEFLATED, -15, 8)
    body = co.compress(raw) + co.flush()
    return GZIP_HEADER + body + struct.pack("<II", crc32(raw), len(raw) & 0xFFFFFFFF)


def pkcs7_pad(data: bytes) -> bytes:
    """PKCS#7 pad to a multiple of 16 (always adds 1..16 bytes)."""
    n = 16 - len(data) % 16
    return data + bytes([n]) * n


def pkcs7_unpad(data: bytes) -> bytes:
    """Strip PKCS#7 padding or raise RblError."""
    if not data or len(data) % 16:
        raise RblError("body length is not a multiple of 16")
    n = data[-1]
    if n < 1 or n > 16 or data[-n:] != bytes([n]) * n:
        raise RblError("bad PKCS#7 padding")
    return data[:-n]


def gunzip_member(gz: bytes):
    """Check the fixed header and inflate. Returns (raw, trailer_crc, isize)."""
    if gz[:10] != GZIP_HEADER:
        raise RblError("gzip header differs from 1f8b0800000000000400")
    d = zlib.decompressobj(-15)
    raw = d.decompress(gz[10:]) + d.flush()
    trailer = d.unused_data
    if len(trailer) != 8:
        raise RblError("gzip trailer is not 8 bytes")
    crc, isize = struct.unpack("<II", trailer)
    if crc != crc32(raw) or isize != len(raw) & 0xFFFFFFFF:
        raise RblError("gzip CRC/ISIZE mismatch")
    return raw, crc, isize


# ---------------------------------------------------------------------------
# Header (SPEC-007 section 1a)
# ---------------------------------------------------------------------------
def header_crc(hdr: bytes) -> int:
    """Header CRC over bytes 0x00..0x5b with the canonical magic (R015)."""
    return crc32(MAGIC_CANON + hdr[4:92])


def check_header_crc(hdr: bytes, use_stored_word: bool = False) -> int:
    """Return the header CRC; optionally over the stored leading word."""
    return crc32(hdr[:92]) if use_stored_word else header_crc(hdr)


def _text(s: str, size: int) -> bytes:
    """ASCII text field, NUL padded."""
    b = s.encode("ascii")
    if len(b) >= size:
        raise RblError("text field too long: " + s)
    return b.ljust(size, b"\x00")


def build_header(raw, body, name, version, sn, timestamp, leading):
    """Assemble the 96-byte header."""
    h = bytearray(leading)
    h += struct.pack("<HHI", ALGO, 0, timestamp)
    h += _text(name, 16) + _text(version, 24) + _text(sn, 24)
    h += struct.pack("<IIII", crc32(body), fnv1a32(raw), len(raw), len(body))
    assert len(h) == 92
    h += struct.pack("<I", header_crc(bytes(h)))
    return bytes(h)


def default_timestamp() -> int:
    """SOURCE_DATE_EPOCH, else the commit time of HEAD, else 0."""
    env = os.environ.get("SOURCE_DATE_EPOCH")
    if env:
        return int(env)
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%ct"], check=True,
                             capture_output=True, text=True,
                             cwd=os.path.dirname(os.path.abspath(__file__)))
        return int(out.stdout.strip())
    except Exception:
        return 0


def pack(raw, name="app", version="2", sn=DEFAULT_SN, timestamp=None,
         sd=True, cpu0_only=False) -> bytes:
    """Run the whole pipeline; refuses oversize inputs (R020/R021)."""
    limit = MAX_RAW_CPU0 if cpu0_only else MAX_RAW
    if len(raw) > limit:
        raise RblError("raw image %d bytes exceeds limit %d" % (len(raw), limit))
    if timestamp is None:
        timestamp = default_timestamp()
    body = aes_cbc_encrypt(pkcs7_pad(gzip_member(raw)))
    pkg = build_header(raw, body, name, version, sn, timestamp,
                       MAGIC_SD if sd else MAGIC_CANON) + body
    if len(pkg) > MAX_PACKAGE:
        raise RblError("package %d bytes exceeds partition %d" % (len(pkg), MAX_PACKAGE))
    return pkg


def verify(pkg: bytes, log=None):
    """Verify a package in SPEC-007-R005 order. Returns (raw, fields)."""
    say = log or (lambda *a: None)
    if len(pkg) < HEADER_SIZE:
        raise RblError("file shorter than the 96-byte header")
    lead = pkg[:4]
    if lead not in (MAGIC_CANON, MAGIC_SD):
        raise RblError("unknown leading word %s" % lead.hex())
    say("leading word  :", lead.hex(), "(canonical)" if lead == MAGIC_CANON else "(SD form)")
    (algo, algo2, ts) = struct.unpack_from("<HHI", pkg, 4)
    name = pkg[0x0C:0x1C].split(b"\0")[0].decode("ascii", "replace")
    ver = pkg[0x1C:0x34].split(b"\0")[0].decode("ascii", "replace")
    sn = pkg[0x34:0x4C].split(b"\0")[0].decode("ascii", "replace")
    (bcrc, hsh, raw_size, pkg_size, hcrc) = struct.unpack_from("<IIIII", pkg, 0x4C)
    f = dict(algo=algo, timestamp=ts, name=name, version=ver, sn=sn,
             body_crc32=bcrc, hash=hsh, raw_size=raw_size, pkg_size=pkg_size,
             hdr_crc32=hcrc, leading=lead.hex())
    for k, v in f.items():
        say("%-14s:" % k, hex(v) if isinstance(v, int) else v)
    if algo != ALGO:
        raise RblError("algo 0x%04x != 0x0102" % algo)
    if header_crc(pkg) != hcrc:
        raise RblError("header CRC mismatch (computed %08x, stored %08x)"
                       % (header_crc(pkg), hcrc))
    if pkg_size != len(pkg) - HEADER_SIZE:
        raise RblError("pkg_size %d != file size - 96" % pkg_size)
    if len(pkg) > MAX_PACKAGE:
        raise RblError("package exceeds the download partition (R021)")
    if raw_size > MAX_RAW:
        raise RblError("raw_size exceeds 0x220000 (R020)")
    body = pkg[HEADER_SIZE:]
    if crc32(body) != bcrc:
        raise RblError("body CRC mismatch")
    raw, _, _ = gunzip_member(pkcs7_unpad(aes_cbc_decrypt(body)))
    if len(raw) != raw_size:
        raise RblError("raw_size field %d != inflated %d" % (raw_size, len(raw)))
    if fnv1a32(raw) != hsh:
        raise RblError("FNV-1a hash mismatch")
    return raw, f


def main(argv=None) -> int:
    """Command line entry point."""
    ap = argparse.ArgumentParser(prog="pack-rbl.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("raw")
    p.add_argument("out")
    p.add_argument("--name", default="app")
    p.add_argument("--version", default="2")
    p.add_argument("--sn", default=DEFAULT_SN)
    p.add_argument("--timestamp", type=int)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--sd", action="store_true", default=True)
    g.add_argument("--canonical", action="store_true")
    p.add_argument("--cpu0-only", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("file")
    v.add_argument("--raw-out")
    u = sub.add_parser("unpack")
    u.add_argument("file")
    u.add_argument("out")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "pack":
            raw = open(a.raw, "rb").read()
            pkg = pack(raw, a.name, a.version, a.sn, a.timestamp,
                       sd=not a.canonical, cpu0_only=a.cpu0_only)
            open(a.out, "wb").write(pkg)
            print("packed %d raw -> %d bytes: %s" % (len(raw), len(pkg), a.out))
        else:
            raw, _ = verify(open(a.file, "rb").read(), print)
            out = a.out if a.cmd == "unpack" else a.raw_out
            if out:
                open(out, "wb").write(raw)
            print("OK: all checks passed")
    except RblError as e:
        print("FAIL:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
