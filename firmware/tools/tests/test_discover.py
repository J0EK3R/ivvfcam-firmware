"""Unit tests for discover.py: parsers against the golden replies built by the C reference
(firmware/tests/vectors/*.hex) and a loopback exchange with a tiny fake camera."""
import importlib.util
import os
import socket
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
VECTORS = os.path.join(HERE, "..", "..", "tests", "vectors")
spec = importlib.util.spec_from_file_location("discover", os.path.join(HERE, "..", "discover.py"))
disc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(disc)


def load_hex(name):
    """Bytes of a golden hex file (comment lines start with #)."""
    out = bytearray()
    for line in open(os.path.join(VECTORS, name), encoding="utf-8"):
        if not line.startswith("#"):
            out += bytes.fromhex(line.replace(" ", ""))
    return bytes(out)


class Parsers(unittest.TestCase):
    def test_search_reply(self):
        r = disc.parse_search_reply(load_hex("search-reply.hex"))
        self.assertEqual(r["uid"], "IVVTEST-021122334455-000000")
        self.assertEqual(r["lan_ip"], "192.168.1.50")
        self.assertEqual(r["session_port"], 10105)
        self.assertEqual(r["version"], 0x200)
        self.assertEqual(r["server_ids"], (0, 0))
        self.assertEqual(r["public_ip"], "0.0.0.0")
        self.assertEqual(r["hash_level"], 1)

    def test_info_reply(self):
        r = disc.parse_info_reply(load_hex("info-reply.hex"))
        self.assertEqual(r["uid"], "IVVTEST-021122334455-000000")
        self.assertEqual(r["model"], "IVVFW-0.1.0")
        self.assertEqual((r["ip"], r["netmask"], r["gateway"]), ("192.168.1.50", "255.255.255.0", "192.168.1.1"))
        self.assertEqual(r["mac"], "02:11:22:33:44:55")
        self.assertEqual((r["device_type"], r["flag"]), (0x88, 1))
        self.assertTrue(r["password_field_zero"])

    def test_nonzero_password_field_is_detected(self):
        data = bytearray(load_hex("info-reply.hex"))
        data[8 + 0xDA] = ord("x")
        self.assertFalse(disc.parse_info_reply(bytes(data))["password_field_zero"])

    def test_malformed_replies_raise(self):
        for bad in (b"", b"1TEG" + bytes(10), load_hex("info-reply.hex")[:100]):
            with self.assertRaises(ValueError):
                disc.parse_search_reply(bad)
        with self.assertRaises(ValueError):
            disc.parse_info_reply(b"\x01" + load_hex("info-reply.hex")[1:])   # wrong type

    def test_requests(self):
        self.assertEqual(len(disc.SEARCH_REQUEST), 20)
        self.assertEqual(disc.info_request(0x1234).hex(), "0000341208000000")


class Loopback(unittest.TestCase):
    def test_ask_collects_a_reply(self):
        """The fake camera answers one datagram; ask() must return it."""
        srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        reply = load_hex("info-reply.hex")

        def serve():
            data, addr = srv.recvfrom(100)
            srv.sendto(reply, addr)

        t = threading.Thread(target=serve)
        t.start()
        got = disc.ask("127.0.0.1", port, disc.info_request(), 0.8)
        t.join()
        srv.close()
        self.assertEqual([d for _, d in got], [reply])


if __name__ == "__main__":
    unittest.main()
