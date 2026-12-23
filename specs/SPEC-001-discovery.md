# SPEC-001 - Discovery

Normative behaviour of the device on the two discovery channels. Background:
[../docs/protocol/10-discovery.md](../docs/protocol/10-discovery.md). Byte order
little-endian unless marked **BE**; offsets absolute within the record.

## 1. LAN search (UDP 10104)

- **SPEC-001-R001 (MUST).** The device MUST listen for UDP search requests on port
  **10104** and accept both broadcast (`255.255.255.255:10104`) and unicast
  requests addressed to the device.
- **SPEC-001-R002 (MUST).** The device MUST recognise a 20-byte request with magic
  `"1TEG"`, command `0x000b` (u16 at offset 0x04) and payload length `0x000c`
  (u16 at 0x06). See vector [vectors/search-request.hex](vectors/search-request.hex).
- **SPEC-001-R003 (MUST).** On a valid search the device MUST reply with a `"1TEG"`
  record, command `0x000c`, containing one device item with the fields below.
- **SPEC-001-R004 (SHOULD).** The device SHOULD send the reply to each of:
  `255.255.255.255:10104`, the requester's unicast `ip:port`, and the requester's
  `x.x.x.255` subnet broadcast (so unicast discovery works across subnets).

### Search-reply item (offsets relative to the item start)

| off | size | type | value/range | meaning |
|---|---|---|---|---|
| +0x00 | 4 | u32 | version/flags | >= 0x100 ⇒ +0x3a carries a hash level |
| +0x04 | 4 | u32 | server id 1 | 0 when not server-logged-in |
| +0x08 | 4 | u32 | server id 2 | 0 when not server-logged-in |
| +0x0c | 4 | u32 | public IP | 0 when offline |
| +0x10 | 2 | u16 | public port | |
| +0x12 | 2 | u16 **BE** | session UDP port | connect target port |
| +0x14 | 4 | u32 (net) | LAN IPv4 | device address |
| +0x18 | 32 | char[32] | UID | |
| +0x38 | 2 | u16 **BE** | secondary port | |
| +0x3a | 1 | u8 | hash level | present only if +0x00 >= 0x100 |
| +0x3b | 1 | u8 | extension flag | non-zero ⇒ 8 more bytes (+0x3c u32 link flag) |

- **SPEC-001-R005 (MUST).** The device MUST report its current session UDP port at
  item +0x12 in **big-endian**, and its LAN IPv4 at +0x14 in network order.
- **SPEC-001-R006 (MUST).** When the device is not logged in to any server, the
  server-id fields (+0x04/+0x08) and public IP (+0x0c) MUST be 0.

## 2. Device-info responder (UDP 17900)

- **SPEC-001-R007 (MUST).** The device MUST answer a UDP 17900 info request with a
  fixed-size info structure. The 8-byte request/response header is
  `{u8 type, u8 sub, u16 seq, u32 len}`; fields below are at payload offsets
  (payload = bytes after the 8-byte header).
- **SPEC-001-R008 (MUST).** The device-type byte MUST be at payload offset 0x0a.
- **SPEC-001-R009 (MUST).** The model string MUST occupy a fixed 16-byte slot at
  payload 0x24..0x33, followed by a `,` field delimiter, with the next field
  starting at 0x34. The model text MUST therefore be at most 14 bytes
  (`len(model) + comma + NUL <= 16`).

### Hardened behaviour (deviation from the original device)

- **SPEC-001-R010 (MUST NOT).** The device MUST NOT include the camera password
  (or any credential) in any discovery or info response. *This is a deliberate
  deviation:* the original device discloses the current password in the UDP-17900
  response at payload offset 0xda without authentication (see
  [../docs/protocol/90-state-and-records.md](../docs/protocol/90-state-and-records.md)).
  An iVVFCam firmware MUST leave that field zeroed/omitted.
- **SPEC-001-R011 (SHOULD NOT).** The device SHOULD NOT expose a write/apply path
  (changing name/password/network) through the unauthenticated UDP-17900 channel.

## 3. General

- **SPEC-001-R012 (MUST).** The device MUST answer discovery while operating
  LAN-only (no server reachable).
- **SPEC-001-R013 (MUST).** UDP-17900 request and response (see the full table in
  [../docs/protocol/10-discovery.md](../docs/protocol/10-discovery.md) section 2):
  - Header (both directions), 8 bytes: `u8 type`, `u8 sub`, `u16 seq` (LE),
    `u32 len` (LE) = **total packet length including the header**. A receiver MUST
    drop a packet whose `len` differs from the received datagram size.
  - Info request: type `0x00`, sub `0x00`, `len` = 8, no payload
    (`00 00 <seq lo> <seq hi> 08 00 00 00`), sent to `255.255.255.255:17900` or
    unicast; the requester increments `seq` per request.
  - Info response: type `0x05`, sub `0x00`, `seq` = the device's own counter,
    `len` = 240 (8-byte header + 232-byte payload), sent from UDP port 17900.
    A peer MUST accept a type-5 response only if the payload is >= 232 bytes.
  - Type `0x03` is the Wi-Fi provisioning family on the same port (SPEC-009
    section 2); type `0x01` is a larger response form of other device families
    and MUST NOT be sent by this device.
- **SPEC-001-R014 (MUST).** Response payload fields an iVVFCam device MUST fill:
  device-type byte `0x88` at 0x0a, own IPv4 address / netmask / gateway / DNS at
  0x0c / 0x10 / 0x14 / 0x18 (network byte order), MAC at 0x1c (6 bytes), model
  string per R009 at 0x24, UID (NUL-terminated, 32-byte slot) at 0xb4. Server
  slots at 0x34/0x54/0x74/0x94 (32 bytes each) MAY be empty (all zero) for a
  LAN-only device; the name field at 0xd4 MAY be empty; the password field at 0xda
  MUST be zero (R010).

## Vectors

- [vectors/search-request.hex](vectors/search-request.hex) - the 20-byte request.
- A search-reply vector is `TBD-hardware` (needs a capture with a known UID to
  publish a device-independent example).
