#!/usr/bin/env python3
"""discover.py - LAN test peer for the iVVFCam discovery channels (SPEC-001).

Sends the search request to UDP 10104 and the info request to UDP 17900 (broadcast, or a single
--host) and prints the parsed replies: UID, addresses, model, session port and a check that the
password field of the info reply is all zero (SPEC-001-R010).

Usage: python3 -I discover.py [--host IP] [--timeout SECONDS]
Exit code 0 if at least one reply was received and every received info reply has a zero
password field; 1 otherwise.  Stdlib only.  Written from SPEC-001 only.
"""
import argparse
import socket
import struct
import sys
import time

SEARCH_REQUEST = bytes.fromhex("31544547" "0b00" "0c00" "01000000" "00000000" "00000000")  # specs/vectors/search-request.hex
SEARCH_PORT = 10104
INFO_PORT = 17900
PASSWORD_OFFSET = 0xDA            # payload offset of the password field, SPEC-001-R010
PASSWORD_LEN = 14


def info_request(seq=1):
    """The 8-byte info request: type 0, sub 0, seq, len 8 (SPEC-001-R013)."""
    return struct.pack("<BBHI", 0, 0, seq & 0xFFFF, 8)


def cstr(raw):
    """Bytes up to the first NUL as text."""
    return raw.split(b"\0", 1)[0].decode("ascii", "replace")


def parse_search_reply(data):
    """Parse a 76-byte 1TEG search reply (SPEC-001 section 1); raises ValueError if malformed."""
    if len(data) < 76 or data[:4] != b"1TEG":
        raise ValueError("not a 1TEG search reply")
    cmd, plen = struct.unpack_from("<HH", data, 4)
    if cmd != 0x000C:
        raise ValueError("command 0x%04x is not a search reply" % cmd)
    item = data[0x10:]
    version, sid1, sid2, pub_ip = struct.unpack_from("<IIII", item, 0)
    pub_port, = struct.unpack_from("<H", item, 0x10)
    session_port, = struct.unpack_from(">H", item, 0x12)
    return {"payload_length": plen, "version": version, "server_ids": (sid1, sid2),
            "public_ip": socket.inet_ntoa(item[0x0C:0x10]), "public_port": pub_port,
            "session_port": session_port, "lan_ip": socket.inet_ntoa(item[0x14:0x18]),
            "uid": cstr(item[0x18:0x38]), "hash_level": item[0x3A] if version >= 0x100 else None}


def parse_info_reply(data):
    """Parse a 240-byte type-5 info reply (SPEC-001 section 2); raises ValueError if malformed."""
    if len(data) < 240:
        raise ValueError("info reply shorter than 240 bytes")
    typ, sub, seq, length = struct.unpack_from("<BBHI", data, 0)
    if typ != 5 or length != len(data):
        raise ValueError("not a type-5 info reply of the announced length")
    pl = data[8:]
    password = pl[PASSWORD_OFFSET:PASSWORD_OFFSET + PASSWORD_LEN]
    return {"seq": seq, "device_type": pl[0x0A], "flag": pl[0x0B],
            "ip": socket.inet_ntoa(pl[0x0C:0x10]), "netmask": socket.inet_ntoa(pl[0x10:0x14]),
            "gateway": socket.inet_ntoa(pl[0x14:0x18]), "dns": socket.inet_ntoa(pl[0x18:0x1C]),
            "mac": ":".join("%02x" % b for b in pl[0x1C:0x22]),
            "model": cstr(pl[0x24:0x34]).rstrip(","), "uid": cstr(pl[0xB4:0xD4]),
            "password_field_zero": password == bytes(PASSWORD_LEN)}


def ask(host, port, request, timeout):
    """Send one request to host:port from an ephemeral socket; collect replies until timeout."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(0.3)
    replies = []
    try:
        sock.sendto(request, (host, port))
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                data, addr = sock.recvfrom(2048)
            except socket.timeout:
                continue
            replies.append((addr, data))
    finally:
        sock.close()
    return replies


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--host", default="255.255.255.255", help="camera IP (default: broadcast)")
    p.add_argument("--timeout", type=float, default=3.0)
    a = p.parse_args(argv)
    ok = True
    got = 0
    for addr, data in ask(a.host, SEARCH_PORT, SEARCH_REQUEST, a.timeout):
        try:
            r = parse_search_reply(data)
        except ValueError as e:
            print("10104 from %s: ignored (%s)" % (addr[0], e))
            continue
        got += 1
        print("10104 from %s: %s" % (addr[0], r))
    for addr, data in ask(a.host, INFO_PORT, info_request(), a.timeout):
        try:
            r = parse_info_reply(data)
        except ValueError as e:
            print("17900 from %s: ignored (%s)" % (addr[0], e))
            continue
        got += 1
        print("17900 from %s: %s" % (addr[0], r))
        if not r["password_field_zero"]:
            print("FAIL password field is not zero (SPEC-001-R010)")
            ok = False
    if not got:
        print("no reply received")
    return 0 if got and ok else 1


if __name__ == "__main__":
    sys.exit(main())
