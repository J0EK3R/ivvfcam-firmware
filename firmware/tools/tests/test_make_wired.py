"""Unit tests for make-wired.py: own CRC blocks must equal the SDK bytes at physical 0x011000."""
import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..")


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mw = load("make_wired", "make-wired.py")
blocks = load("blocks_t", "blocks.py")


class MakeWired(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = bytes(range(256)) * 3 + b"tail"          # not a multiple of 32
        self.path = lambda n: os.path.join(self.tmp.name, n)
        open(self.path("raw.bin"), "wb").write(self.raw)

    def write_all_app(self, app_blocks):
        # Bootloader area (any bytes), then the application blocks, then a CPU1-like tail.
        open(self.path("all.bin"), "wb").write(b"\xAB" * mw.APP_PHYS + app_blocks + b"\xCD" * 100)

    def run_tool(self):
        # The tool prints "FAIL ..." for the negative case; keep it out of the test output.
        with contextlib.redirect_stdout(io.StringIO()):
            return self.call_main()

    def call_main(self):
        return mw.main([self.path("raw.bin"), self.path("all.bin"), self.path("flash.bin"),
                        self.path("layout.txt"), "--image", "t"])

    def test_matching_sdk_output_is_cut_out(self):
        ours = blocks.to_blocks(self.raw)
        self.write_all_app(ours)
        self.assertEqual(self.run_tool(), 0)
        self.assertEqual(open(self.path("flash.bin"), "rb").read(), ours)   # no bootloader, no tail
        text = open(self.path("layout.txt")).read()
        self.assertIn("flash_start = 0x011000", text)
        self.assertIn("protected = 0x3DA000-0x3FFFFF", text)

    def test_other_crc_order_is_rejected(self):
        self.write_all_app(blocks.to_blocks(self.raw, order="little"))
        self.assertEqual(self.run_tool(), 1)
        self.assertFalse(os.path.exists(self.path("flash.bin")))


if __name__ == "__main__":
    unittest.main()
