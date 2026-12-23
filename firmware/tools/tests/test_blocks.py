"""Host tests for blocks.py (SPEC-010 section 2)."""
import importlib.util
import os
import unittest

spec = importlib.util.spec_from_file_location(
    "blocks", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blocks.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


class Blocks(unittest.TestCase):
    def test_crc_check_value(self):
        # poly 0x8005, init 0 gives the catalogue check value 0xFEE8; with the
        # SPEC-010 init 0xFFFF the same message gives 0xAEE7.
        self.assertEqual(B.crc16(b"123456789", init=0), 0xFEE8)
        self.assertEqual(B.crc16(b"123456789"), 0xAEE7)

    def test_ratio_and_padding(self):
        raw = bytes(range(100))
        phys = B.to_blocks(raw)
        self.assertEqual(len(phys), 4 * 34)  # 100 -> 128 padded
        self.assertEqual(B.from_blocks(phys)[:100], raw)
        self.assertEqual(B.from_blocks(phys)[100:], b"\xff" * 28)

    def test_both_orders_roundtrip(self):
        raw = os.urandom(320)
        for o in ("big", "little"):
            self.assertEqual(B.from_blocks(B.to_blocks(raw, o), o), raw)
        self.assertNotEqual(B.to_blocks(raw, "big"), B.to_blocks(raw, "little"))

    def test_corruption(self):
        phys = bytearray(B.to_blocks(bytes(64)))
        phys[40] ^= 1
        self.assertFalse(B.verify_blocks(bytes(phys)))
        with self.assertRaises(B.BlockError):
            B.from_blocks(bytes(phys)[:-1])

    def test_address_math(self):
        self.assertEqual(B.logical_to_physical(0x010000), 0x011000)
        self.assertEqual(B.logical_to_physical(0x1B0000), 0x1CB000)
        self.assertEqual(B.physical_to_logical(0x1DC000), 0x1C0000)


if __name__ == "__main__":
    unittest.main()
