# SPEC-004 - Media (A/V)

Normative A/V transport. Background:
[../docs/protocol/50-media.md](../docs/protocol/50-media.md). Byte order
little-endian; offsets absolute within the `2TEG` type-3 record.

## 1. Start / stop

- **SPEC-004-R001 (MUST).** The device MUST start/stop media on control class 0x00
  sub 1, payload `u32 channel` (0 = main) + `u32 mask` (bit0 video, bit1 audio;
  mask 0 = stop).
- **SPEC-004-R002 (MUST).** On a live request the device MUST reply with a
  media-parameters control response (class 0x00) declaring channel counts,
  resolution, frame rate and codec identifiers, then stream frames.
- **SPEC-004-R003 (MUST).** The device MUST support talk-channel control on class
  0x01 (sub 0/1) if it has an audio-out path; a unit without a speaker MAY reject
  it. (The reference unit has no speaker.)

## 2. A/V fragment (type 3)

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | channel / link index (A/V reliable channel = 2) |
| 0x0c | 2 | u16 | audio codec hint (2 = Opus) |
| 0x0e | 2 | u16 | subtype: 0 video/multi-fragment, 1/2 single-packet audio, 3 transparent |

### Video (subtype 0)

| off | size | type | meaning |
|---|---|---|---|
| 0x10 | 2 | u16 | frame id |
| 0x12 | 2 | u16 | fragment index |
| 0x14 | 4 | u32 | chunk length (0x408 except the last fragment) |
| 0x18 | .. | bytes | chunk; fragment 0 begins with a 16-byte frame header, data from 0x28 |

Fragment-0 frame header: `u32 frame length` (incl. trailer), `u32 fragment count`,
`u16 width`, `u16 height`, `u32 timestamp(ms)`.

### Audio (subtype 1/2)

| off | size | type | meaning |
|---|---|---|---|
| 0x10 | 4 | u32 | frame id |
| 0x14 | 4 | u32 | length |
| 0x18 | 4 | u32 | timestamp (ms) |
| 0x1c | .. | bytes | audio payload |

- **SPEC-004-R004 (MUST).** Video frames MUST be reassembled per SPEC-002 (group by
  frame id, order by fragment index, to `dgtotal`); fragment 0's 16-byte header is
  not counted in the chunk length and MUST be removed before decode.
- **SPEC-004-R005 (MUST).** For the MJPEG profile the reassembled frame is a JPEG
  (`FF D8`..`FF D9`) followed by a 5-byte trailer (1 pad + u32 LE JPEG length) that
  MUST be stripped before decode.
- **SPEC-004-R006 (MUST).** For an H.264 profile the payload MUST be Annex-B
  (`00 00 00 01`, SPS/PPS before an IDR). H.265 MUST NOT be used.
- **SPEC-004-R007 (MUST).** Audio MUST be IMA-ADPCM in 516-byte blocks (4-byte IMA
  header + 512 bytes = 1025 samples, 8 kHz mono) for the ADPCM profile, or Opus
  when the codec hint/identifier indicates Opus.

## 3. Profiles

| profile | video | audio | notes |
|---|---|---|---|
| reference unit | MJPEG 640x480, nominal 20 fps | IMA-ADPCM 8 kHz/16-bit/mono | resolution writes ignored |
| H.264 variant (other families, out of scope - R012) | H.264 Annex-B | IMA-ADPCM or Opus | not implemented |

- **SPEC-004-R008 (MUST).** The device MUST declare its actual codec and resolution
  in the media-parameters response; a peer MUST follow the declared values.
- **SPEC-004-R012 (MUST, scope decision).** The iVVFCam firmware for the BK7256
  reference unit implements **only** the reference-unit profile (MJPEG + IMA-ADPCM).
  The H.264 and Opus variants belong to other camera families of the same protocol;
  the BK7256 reference firmware contains no H.264 or Opus code path and streams
  only from the SoC's JPEG encoder. H.264/Opus are **out of scope**; the device MUST
  never declare them. The wire rules R006/R007 for those codecs stay in this spec
  only so that a peer implementation can recognise them.

## 4. Pacing / reliability

- **SPEC-004-R009 (MUST).** A peer MUST ACK completed frames (SPEC-002-R009) during
  streaming.
- **SPEC-004-R010 (SHOULD).** A peer SHOULD re-send the live request about every
  6 s if the device's reported stream mask differs from the wanted mask.
- **SPEC-004-R011 (`TBD-hardware`).** NAK/retransmit behaviour under packet loss,
  the I-frame-request record layout, GOP/keyframe cadence for H.264 variants, and
  any sub-stream (channel != 0) are unconfirmed.
