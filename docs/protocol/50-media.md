# 50 - Media transport (A/V frames)

Live audio/video flows as `2TEG` type-3 records on the session UDP port. Byte
order little-endian; offsets absolute within the record. See
[20-transport.md](20-transport.md) for the reliable-frame header and ACK/NAK.

## Starting and stopping the stream

| purpose | class | sub | payload |
|---|---|---|---|
| Live media on/off | 0x00 | 1 | `u32 channel` (0 = main), `u32 mask` (bit0 video, bit1 audio; mask 0 = stop) |
| Talk (two-way audio) on/off | 0x01 | 0/1 | none |
| Heartbeat | 0x02 | 0 | `u32 0, u16 counter, u16 0` |

After the live request the camera replies with a media-parameters response
(control response, class 0x00, with the stream parameters) and then streams
frames.

**Observed media parameters (2026-12-02):** single video + single audio channel,
**640x480 at a nominal 20 fps**, video codec **MJPEG** (`MJPG`), audio **8000 Hz,
16-bit, 1 channel** (IMA-ADPCM). Measured streaming rate ~14.4 fps, average JPEG
~20 KB/frame (~2.3 Mbit/s), audio continuous (~7.8 packets/s).

## A/V frame fragment (type 3)

Within the type-3 record (after the 8-byte `2TEG` header):

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | channel / link index (also the reliable channel: 2 for the A/V stream) |
| 0x0c | 2 | u16 | audio codec hint (2 = Opus) |
| 0x0e | 2 | u16 | subtype: 0 = video (or multi-fragment) frame, 1/2 = single-packet audio, 3 = transparent |

### Video (subtype 0)

| off | size | type | meaning |
|---|---|---|---|
| 0x10 | 2 | u16 | frame id (increments per frame; shared counter with audio) |
| 0x12 | 2 | u16 | fragment index (0 .. count-1) |
| 0x14 | 4 | u32 | chunk length (1032 = 0x408 for all but the last fragment) |
| 0x18 | .. | bytes | chunk; **fragment 0** begins with a 16-byte frame header (not counted in the chunk length), payload from 0x28 |

Fragment-0 frame header (16 bytes):

| off | size | type | meaning |
|---|---|---|---|
| +0x00 | 4 | u32 | frame length (including trailer) |
| +0x04 | 4 | u32 | fragment count |
| +0x08 | 2 | u16 | width |
| +0x0a | 2 | u16 | height |
| +0x0c | 4 | u32 | timestamp in ms (camera uptime) |

For fragment index > 0 the chunk data starts at 0x18 (no frame header).
Maximum 2048 fragments per frame.

**MJPEG payload (reference variant):** the reassembled frame is a JPEG
(`FF D8 ... FF D9`) followed by a 5-byte trailer (1 pad byte + `u32` little-endian
JPEG length); strip the trailer before decoding. Observed frames: baseline JPEG
640x480. For an H.264 variant the payload would instead be H.264 Annex-B
(`00 00 00 01`, SPS/PPS before an IDR); the reference camera does not use H.265.

### Audio (subtype 1/2)

| off | size | type | meaning |
|---|---|---|---|
| 0x10 | 4 | u32 | frame id |
| 0x14 | 4 | u32 | length |
| 0x18 | 4 | u32 | timestamp (ms) |
| 0x1c | .. | bytes | audio payload |

Audio is **IMA-ADPCM** in 516-byte blocks (a 4-byte IMA header + 512 bytes =
1025 samples, 8 kHz mono), delivered as single-packet audio records (observed
544-byte records). A variant may instead use Opus (audio hint 2 / codec `OPUS`).

## Reassembly and pacing

- Reassemble video by frame id and fragment index per
  [20-transport.md](20-transport.md); frame 0's 16-byte header is extra, not part
  of the chunk length.
- ACK completed frames (type 4). On a loss-free LAN the reference camera streamed
  at the same rate with and without ACKs for ~20 s (observed 2026-12-02), but a
  client should ACK like a normal receiver; behaviour under packet loss
  (NAK/retransmit timing) is `TBD-hardware`.
- A client should re-send the live request about every 6 s if the camera's
  reported stream mask does not match the wanted mask.

## I-frame request

A fixed control record requests a key frame (for H.264 variants). The exact
28-byte layout is not documented yet (`TBD-hardware`); not needed for the MJPEG
variant (every MJPEG frame is intra).
