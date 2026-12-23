"""Host tests for pack-rbl.py (SPEC-007), vectors from specs/vectors/*.md.

Run: python3 -I -m unittest discover -s firmware/tools/tests -v
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "pack-rbl.py")
spec = importlib.util.spec_from_file_location("pack_rbl", TOOL)
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

# vectors/rbl-header.md section 2 (toy package)
TOY_RAW = bytes(range(64))
TOY_TS = 1767225600
TOY_GZ = bytes.fromhex("""
1f 8b 08 00 00 00 00 00 04 00 63 60 64 62 66 61
65 63 e7 e0 e4 e2 e6 e1 e5 e3 17 10 14 12 16 11
15 13 97 90 94 92 96 91 95 93 57 50 54 52 56 51
55 53 d7 d0 d4 d2 d6 d1 d5 d3 37 30 34 32 36 31
35 33 b7 b0 b4 b2 b6 b1 b5 b3 07 00 8c ce 0e 10
40 00 00 00
""")
TOY_HDR = bytes.fromhex("""
52 42 4c 00 02 01 00 00 00 b9 55 69 61 70 70 00
00 00 00 00 00 00 00 00 00 00 00 00 32 00 00 00
00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
00 00 00 00 30 30 30 31 30 32 30 33 30 34 30 35
30 36 30 37 30 38 30 39 00 00 00 00 b3 c1 08 01
05 09 3a 6d 40 00 00 00 60 00 00 00 3a f0 19 55
""")
TOY_BODY = bytes.fromhex("""
99 d1 c9 5a a8 ab 5c e9 26 c4 2a 9f 81 c8 99 96
99 7d 4f f6 5b 13 66 15 7e 8a f6 f4 31 a0 13 86
15 77 71 51 e0 6d 85 28 4b de 57 d4 8f 45 4a a4
d7 be e2 7f b5 33 9e c6 52 83 27 82 2d 6e 33 9c
6e 90 3e 3e 3f 85 fd 88 ab 87 3b cc 4b c2 ab 74
dd fd d9 03 40 0a 89 5b 77 83 1d 9a 33 dc 77 77
""")


class AesAndChecksums(unittest.TestCase):
    def test_aes_block_vector(self):  # ota-image.md
        pt = b"iVVFCam OTA test"
        self.assertEqual(P.aes_cbc_encrypt(pt).hex(), "b08383f9ad058b469a75340a1366e489")
        self.assertEqual(P.aes_cbc_decrypt(bytes.fromhex("b08383f9ad058b469a75340a1366e489")), pt)

    def test_toy_checksums(self):  # rbl-header.md section 2
        self.assertEqual(P.fnv1a32(TOY_RAW), 0x6D3A0905)
        self.assertEqual(P.crc32(TOY_RAW), 0x100ECE8C)

    def test_openssl_crosscheck(self):
        if not shutil.which("openssl"):
            self.skipTest("no openssl")
        data = os.urandom(160)
        out = subprocess.run(
            ["openssl", "enc", "-aes-256-cbc", "-nopad", "-K", P.KEY.hex(), "-iv", P.IV.hex()],
            input=data, capture_output=True, check=True).stdout
        self.assertEqual(P.aes_cbc_encrypt(data), out)


class ToyPackage(unittest.TestCase):
    def test_gzip_member(self):
        gz = P.gzip_member(TOY_RAW)
        self.assertEqual(len(gz), 84)
        self.assertEqual(gz, TOY_GZ)
        self.assertEqual(gz[:10].hex(), "1f8b0800000000000400")

    def test_padding(self):
        self.assertEqual(len(P.pkcs7_pad(TOY_GZ)) - len(TOY_GZ), 12)

    def test_canonical_pack_exact(self):
        pkg = P.pack(TOY_RAW, timestamp=TOY_TS, sd=False)
        self.assertEqual(len(pkg), 192)
        self.assertEqual(pkg[:96], TOY_HDR)
        self.assertEqual(pkg[96:], TOY_BODY)
        self.assertEqual(P.crc32(pkg[96:]), 0x0108C1B3)
        self.assertEqual(P.header_crc(pkg), 0x5519F03A)
        import hashlib
        self.assertEqual(hashlib.sha256(pkg).hexdigest(),
                         "7487e935f8d08144ff0e980da815833418b93c6939e066a87238bdfa77a620c6")

    def test_sd_pack_exact(self):
        import hashlib
        pkg = P.pack(TOY_RAW, timestamp=TOY_TS, sd=True)
        self.assertEqual(pkg[:4].hex(), "2020800c")
        self.assertEqual(hashlib.sha256(pkg).hexdigest(),
                         "805912d32706a2c78b3913a17fd8b895fa095bfb835971c0a44f6f34f893ae96")

    def test_verify_both_forms(self):
        for sd in (True, False):
            raw, f = P.verify(P.pack(TOY_RAW, timestamp=TOY_TS, sd=sd))
            self.assertEqual(raw, TOY_RAW)
            self.assertEqual((f["name"], f["version"], f["sn"]), ("app", "2", "00010203040506070809"))

    def test_defaults_and_determinism(self):
        a = P.pack(TOY_RAW, timestamp=5)
        self.assertEqual(a, P.pack(TOY_RAW, timestamp=5))
        self.assertEqual(a[0x0C:0x10], b"app\0")

    def test_roundtrip_100k(self):
        raw = bytes((i * 7 + (i >> 8)) & 0xFF for i in range(100 * 1024))
        pkg = P.pack(raw, timestamp=1)
        self.assertEqual(P.verify(pkg)[0], raw)


class StockHeader(unittest.TestCase):
    def test_reference_header_crc(self):  # rbl-header.md section 1 (header only)
        h = bytearray(bytes.fromhex("2020800c") + bytes.fromhex("02010000") + bytes.fromhex("94 98 c9 66"))
        h += b"app".ljust(16, b"\0") + b"2".ljust(24, b"\0") + b"00010203040506070809".ljust(24, b"\0")
        h += bytes.fromhex("bbe723c5" "74f6706b" "80891c00" "401a0e00")
        self.assertEqual(len(h), 92)
        self.assertEqual(P.check_header_crc(bytes(h)), 0xFEAF96C4)
        self.assertEqual(P.check_header_crc(bytes(h), use_stored_word=True), 0x4BAE04D8)


class Negative(unittest.TestCase):
    def setUp(self):
        self.pkg = P.pack(TOY_RAW, timestamp=TOY_TS, sd=True)

    def bad(self, data):
        with self.assertRaises(P.RblError):
            P.verify(data)

    def test_flipped_body(self):
        b = bytearray(self.pkg)
        b[100] ^= 1
        self.bad(bytes(b))

    def test_wrong_pkg_size(self):
        b = bytearray(self.pkg)
        b[0x58] += 16
        self.bad(bytes(b))

    def test_truncated(self):
        self.bad(self.pkg[:-16])
        self.bad(self.pkg[:50])

    def test_bad_leading_word(self):
        self.bad(b"\0\0\0\0" + self.pkg[4:])

    def test_header_crc_over_stored_word(self):
        b = bytearray(self.pkg)
        import struct
        b[0x5C:0x60] = struct.pack("<I", P.check_header_crc(bytes(b), True))
        self.bad(bytes(b))

    def test_oversize(self):
        with self.assertRaises(P.RblError):
            P.pack(b"\0" * (P.MAX_RAW + 1))
        with self.assertRaises(P.RblError):
            P.pack(b"\0" * (P.MAX_RAW_CPU0 + 1), cpu0_only=True)


class Cli(unittest.TestCase):
    def test_cli(self):
        d = tempfile.mkdtemp()
        try:
            raw, out, back = (os.path.join(d, n) for n in ("r.bin", "o.bin", "b.bin"))
            with open(raw, "wb") as fh:
                fh.write(TOY_RAW)
            run = lambda *a: subprocess.run([sys.executable, "-I", TOOL, *a], capture_output=True, text=True)
            self.assertEqual(run("pack", raw, out, "--timestamp", "1767225600", "--cpu0-only").returncode, 0)
            self.assertEqual(run("verify", out).returncode, 0)
            self.assertEqual(run("unpack", out, back).returncode, 0)
            with open(back, "rb") as fh:
                self.assertEqual(fh.read(), TOY_RAW)
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
