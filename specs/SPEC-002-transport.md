# SPEC-002 - Session transport and reliability

Normative `2TEG` record layer. Background:
[../docs/protocol/20-transport.md](../docs/protocol/20-transport.md). Byte order
little-endian; offsets absolute within the record.

## 1. Record framing

- **SPEC-002-R001 (MUST).** Every session record MUST begin with magic `"2TEG"`
  (4 bytes), a u16 record type (0x04), and a u16 length (0x06) equal to the number
  of bytes after this 8-byte header. The full record is `8 + length` bytes.
- **SPEC-002-R002 (MUST).** The device MUST accept several records back-to-back in
  one UDP datagram and process each in order.
- **SPEC-002-R003 (MUST).** Record types: 0 NAT punch, 1 control command, 2 control
  response, 3 A/V / reliable frame, 4 ACK/NAK, 6 transparent. The device MUST
  ignore records whose length field is inconsistent with the datagram bounds.

## 2. Reliable frames (type 3)

The 28-byte reliable header follows the 8-byte record header:

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | channel (1 = control/list, 2 = A/V stream) |
| 0x0c | 4 | u32 | subtype (0x00030001 for a control datagram over the reliable layer) |
| 0x10 | 4 | u32 | packet id: low16 = frame id (shared by all fragments; echoed in ACK); high16 = fragment index |
| 0x14 | 4 | u32 | this fragment's payload length (<= 0x408 = 1032) |
| 0x18 | 4 | u32 | fragment count |
| 0x1c | 4 | u32 | reserved (0) |
| 0x20 | 4 | u32 | total reassembled length (`dgtotal`), repeated on every fragment |
| 0x24 | .. | bytes | fragment payload |

- **SPEC-002-R004 (MUST).** Reliable fragment payload MUST be clamped to **0x408
  (1032)** bytes; the last fragment MAY be shorter.
- **SPEC-002-R005 (MUST).** When sending a payload larger than one fragment, the
  device MUST set the same frame id (packet-id low16) on all fragments, the
  fragment index in packet-id high16 (0 .. count-1), the total fragment count at
  0x18, and the full reassembled length at 0x20 on **every** fragment.
- **SPEC-002-R006 (MUST).** A receiver MUST reassemble by grouping on frame id,
  ordering by fragment index, and concatenating `0x14`-length bytes from offset
  0x24 until `dgtotal` bytes are collected; it MUST use `dgtotal` (0x20) as the
  completion target, **not** the per-fragment length (0x14).
- **SPEC-002-R007 (MUST).** The device MUST send all fragments of a datagram up
  front and MUST re-send the whole set (with a fresh frame id) until it is ACKed.
- **SPEC-002-R008 (SHOULD).** A receiver SHOULD de-duplicate by frame id so a
  re-sent datagram is not parsed twice.

## 3. ACK / NAK (type 4)

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | session id |
| 0x0c | 1 | u8 | counter (any increasing value) |
| 0x0d | 2 | u8[2] | 0 |
| 0x0f | 1 | u8 | entry count `n` |
| 0x10 | n*8 | entries | 8-byte entries |

Entry: complete-frame `01 02 00 00 | u16 frame_id | ff ff`; NAK
`00 00 00 00 | u16 frame_id | u16 fragment_index`.

- **SPEC-002-R009 (MUST).** A receiver MUST ACK every received type-3 frame, with
  `frame_id` = that frame's packet-id low16.
- **SPEC-002-R010 (MUST).** The device MUST advance its send window on receiving a
  valid ACK and MUST ignore an ACK whose frame id is out of range.
- **SPEC-002-R011 (SHOULD).** A peer SHOULD emit ACK/NAK lists at roughly 40 ms
  intervals during streaming.
- See vector [vectors/ack-frame.hex](vectors/ack-frame.hex).

## 4. TCP transport (`3TEG`)

- **SPEC-002-R012 (MAY).** The device MAY additionally accept `2TEG` records over
  TCP on port 10105, each wrapped as
  `"3TEG" | u32 0x105 | u32 length | u32 session | u32 server-id-2 | <2TEG>`
  (<= ~0x5f4 bytes per unit); in TCP mode ACK/NAK MUST NOT be generated.
- **SPEC-002-R013 (`TBD-hardware`).** Whether TCP 10105 is offered is unit/variant
  dependent (closed on the reference unit).

## 5. Limits

- **SPEC-002-R014 (MUST).** A single reliable control reply MUST fit within the
  reliable layer's maximum message size (roughly ~53 KB); larger data is out of
  scope for a single datagram.
