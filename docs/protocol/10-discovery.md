# 10 - Discovery (search and info)

Two discovery mechanisms exist on the local network: a `1TEG` search on UDP
10104, and a separate device-info responder on UDP 17900. Both work without any
server. Byte order is little-endian unless a field is marked **BE**; offsets are
absolute within the record (byte 0 = first byte of the magic).

## 1. LAN search (`1TEG`, UDP 10104)

A client broadcasts a search request to `255.255.255.255:10104`; the camera
answers with its UID, LAN address and session UDP port.

### Search request - 20 bytes

| off | size | type | value | meaning |
|---|---|---|---|---|
| 0x00 | 4 | char[4] | `"1TEG"` | magic |
| 0x04 | 2 | u16 | 0x000b | command: search request |
| 0x06 | 2 | u16 | 0x000c (12) | payload length |
| 0x08 | 4 | u32 | 1 | reserved |
| 0x0c | 4 | u32 | 0 | reserved |
| 0x10 | 4 | u32 | 0 | reserved |

Full request bytes (hex):
`31 54 45 47 0b 00 0c 00 01 00 00 00 00 00 00 00 00 00 00 00`
(see [../../specs/vectors/search-request.hex](../../specs/vectors/search-request.hex)).

A typical client repeats the request every 500 ms for the first ~16 rounds, then
every ~3000 ms.

### Search response - command 0x000c

The camera sends the response to `255.255.255.255:10104`, to the requester's
`ip:port` (unicast), and to the requester's `x.x.x.255` subnet broadcast, so a
unicast search to the camera's IP works across routers as well.

Header (8 bytes) then an item count, then one item:

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | char[4] | `"1TEG"` |
| 0x04 | 2 | u16 | 0x000c (search response) |
| 0x06 | 2 | u16 | payload length (0x44 for one item) |
| 0x08 | 4 | u32 | 1 |
| 0x0c | 4 | u32 | item count (1) |
| 0x10 | .. | item | device item (below) |

Item layout (offsets relative to the item start at 0x10):

| off | size | type | meaning |
|---|---|---|---|
| +0x00 | 4 | u32 | version/flags (>= 0x100 means item byte +0x3a carries a password-hash level) |
| +0x04 | 4 | u32 | server id 1 (0 while the camera has never logged in to a server) |
| +0x08 | 4 | u32 | server id 2 |
| +0x0c | 4 | u32 | public IP as seen by a server (0 when offline) |
| +0x10 | 2 | u16 | public port |
| +0x12 | 2 | u16 **BE** | **camera session UDP port** - the connect target port |
| +0x14 | 4 | u32 (net order) | camera LAN IPv4 address |
| +0x18 | 32 | char[32] | UID |
| +0x38 | 2 | u16 **BE** | secondary port |
| +0x3a | 1 | u8 | password-hash level (present only when +0x00 >= 0x100) |
| +0x3b | 1 | u8 | extension flag; if non-zero, 8 more bytes follow (+0x3c u32 = link flag) |

The base item is 60 bytes (68 if the extension flag is set).

**Observed (2026-12-02):** a real camera answered unicast and broadcast with a
76-byte reply: version 0x200, server ids 0 (not server-logged-in at that moment),
session UDP port carried **BE** at +0x12, LAN IP at +0x14, hash level 1. The
session port changed across reboots/service restarts (observed values differed
after a reset and after a settings change), confirming the port is dynamic.

## 2. Device-info responder (UDP 17900)

A second discovery family uses UDP 17900. A client sends an 8-byte request and
the camera replies with a device-info structure.

### Request - 8 bytes

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 1 | u8 | type |
| 0x01 | 1 | u8 | sub |
| 0x02 | 2 | u16 | sequence |
| 0x04 | 4 | u32 | length (8) |

### Response

The camera returns a fixed-size info structure (the "little device" response).
Every field below is counted from the start of the **payload** (payload =
packet bytes after the 8-byte request/response header):

| payload off | size | type | meaning |
|---|---|---|---|
| 0x0a | 1 | u8 | device-type byte |
| 0x24 | 16 | char[16] | model string, in a fixed 16-byte slot, followed by a `,` field delimiter |
| 0x34 | .. | char | first configured server string (next field) |
| ... | | | further server strings |
| 0xda | up to 13 | char | **password field** (see note below) |

The model string occupies a fixed 16-byte slot at payload 0x24..0x33 and the
responder appends a `,` delimiter; the next field starts hard at 0x34. So the
on-wire model text plus its comma and terminator must fit 16 bytes.

**Discovery-time password exposure.** The device-info response at payload offset
0xda carries the camera's **current** password (the same value the camera
authenticates connects against), in clear text, with no authentication required
to elicit it. Any host on the LAN can therefore read the current camera password
by sending the 17900 request. This is a significant weakness; see
[40-authentication.md](40-authentication.md) and
[90-state-and-records.md](90-state-and-records.md). A hardened re-implementation
**should not** disclose the password here (see `SPEC-001`).

**Observed (2026-12-02):** a real camera answered on UDP 17900 with a 240-byte
response carrying the device-type byte, the model string in the 16-byte slot
(followed by `,`), the configured server strings, and two short trailing ASCII
fields near the end.

## Relation to the connect step

From a search reply the client takes the **session UDP port** (+0x12, BE) and
the **camera LAN IP** (+0x14) and sends the connect request there; the server-id
fields (+0x04/+0x08) are echoed into the connect request (and are 0 for a camera
that is not server-logged-in). See [30-connection.md](30-connection.md).
