# 20 - Session transport (`2TEG` record layer)

Once connected (see [30-connection.md](30-connection.md)) all traffic flows as
`2TEG` records on the camera's session UDP port. A single UDP datagram may carry
several `2TEG` records back to back; a receiver loops over them. Byte order is
little-endian; offsets are absolute within the record.

## Record header - 8 bytes

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | char[4] | `"2TEG"` magic |
| 0x04 | 2 | u16 | record type |
| 0x06 | 2 | u16 | length of the rest (the full record is 8 + length) |

### Record types

| type | direction | meaning |
|---|---|---|
| 0 | both | NAT hole punch (used for remote/P2P setup; not needed on the LAN) |
| 1 | both | control command (class/sub/n/data) |
| 2 | cam -> client | control response (same class/sub as the request) |
| 3 | cam -> client | A/V frame fragment, and reliable carrier for large control replies |
| 4 | client -> cam | ACK/NAK for reliable (type-3) frames |
| 6 | both | transparent data |

Control command framing (type 1) and the class/sub table are in
[60-control-commands.md](60-control-commands.md). The A/V fragment format
(type 3) is in [50-media.md](50-media.md).

## Reliable frames (type 3) and ACK/NAK (type 4)

Type-3 records carry two kinds of payload: A/V frames, and **large control
replies** that do not fit a single datagram (for example the SD-card file list).
Each type-3 frame is acknowledged by the receiver with a type-4 record.

### Reliable frame header (within a type-3 record)

Offsets are within the type-3 record; the 8-byte `2TEG` header is at 0x00..0x07,
then a 28-byte reliable header (seven u32 words):

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | channel (1 = control/list channel; 2 = live/SD-play A/V stream) |
| 0x0c | 4 | u32 | subtype (0x00030001 for a control datagram carried over the reliable layer) |
| 0x10 | 4 | u32 | packet id: **low 16 bits** = frame/message id (same for all fragments of one datagram, and the value the ACK echoes); **high 16 bits** = fragment index (0 .. fragment count-1) |
| 0x14 | 4 | u32 | this fragment's payload length, clamped to 0x408 (1032); the last fragment is shorter |
| 0x18 | 4 | u32 | fragment count (same on every fragment) |
| 0x1c | 4 | u32 | reserved (0) |
| 0x20 | 4 | u32 | total reassembled payload length (`dgtotal`), repeated on every fragment |
| 0x24 | .. | bytes | fragment payload (this fragment's length bytes) |

**Reassembly rule.** Group fragments by frame id (`packet id & 0xffff`), order
them by fragment index (`packet id >> 16`, 0 .. fragment count-1), and
concatenate their payloads (fragment-length bytes each, from record offset 0x24)
until `dgtotal` bytes have been collected. The completion target is `dgtotal` -
**not** the per-fragment length at 0x14, and there is no byte-level fragment
offset and no per-fragment "last" flag; use the index and the fragment count.

A frequent client bug is to treat the per-fragment length (0x14) as the datagram
total and stop after fragment 0; for a list that spans several fragments this
decodes only the entries in fragment 0 and drops the rest (see
[61-control-classes/class-0x0f-sdcard.md](61-control-classes/class-0x0f-sdcard.md)
for the exact first-fragment entry count).

### Delivery model

The camera sends **all** fragments of a datagram up front (not stop-and-wait)
and **re-sends the entire set** with a fresh frame id until it is acknowledged.
A client must ACK every received type-3 frame; ACKing stops the re-send storm.
(Confirmed on the device with a multi-fragment file list, 2026-12-09.)

### ACK / NAK record (type 4)

Sent by the receiver (client -> camera):

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | session id |
| 0x0c | 1 | u8 | counter (free-running; any increasing value) |
| 0x0d | 1 | u8 | 0 |
| 0x0e | 1 | u8 | 0 |
| 0x0f | 1 | u8 | number of entries that follow (`n`) |
| 0x10 | n*8 | entries | 8 bytes each (below) |

Entry (8 bytes):

| bytes | meaning |
|---|---|
| `01 02 00 00` | complete-frame tag |
| u16 | frame id (= reliable-header packet id, low 16 bits) |
| `ff ff` | |

A NAK (missing fragment) entry uses the form `00 00 00 00`, u16 frame id, u16
fragment index. The camera keys on the frame id; an out-of-range id is ignored.

A typical client emits ACK/NAK lists about every 40 ms during streaming. See
[50-media.md](50-media.md) for A/V pacing.

## MTU / fragmentation limits

- Reliable fragment payload is clamped to **0x408 (1032) bytes**.
- A single control reply message is bounded well above typical list sizes
  (roughly ~53 KB); larger payloads than one datagram are handled by the
  reliable fragmentation above.

## TCP transport (`3TEG`)

As an option the client may connect to the camera on **TCP 10105** and wrap each
`2TEG` record in a `3TEG` frame:

```
"3TEG" | u32 0x105 | u32 length | u32 session | u32 server-id-2 | <2TEG record...>
```

(up to ~0x5f4 bytes per wrapped unit). In TCP mode no ACK/NAK is generated (TCP
provides reliability). On the reference camera TCP 10105 was **closed** (observed
2026-12-02), so this transport is not available on that unit; it is documented
for completeness and marked `TBD-hardware` for devices where the port is open.
