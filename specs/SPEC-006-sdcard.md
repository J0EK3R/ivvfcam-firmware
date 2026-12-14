# SPEC-006 - SD card

Normative SD-card behaviour (control class 0x0f). Background:
[../docs/protocol/61-control-classes/class-0x0f-sdcard.md](../docs/protocol/61-control-classes/class-0x0f-sdcard.md)
and [../docs/protocol/70-sdcard-and-recording.md](../docs/protocol/70-sdcard-and-recording.md).
Byte order little-endian; offsets within the control payload.

## 1. Sub-opcode map

| sub | direction | meaning | request n |
|---|---|---|---|
| 0 | both | read config + status | 0 |
| 1 | peer->dev | set config | 120 |
| 2 | both | list files | 0 |
| 3 | peer->dev | playback control | 120 |
| 4 | peer->dev | format | 0 |
| 5 | dev->peer | playback frame | - |
| 6 | peer->dev | download file | 104 |
| 7 | dev->peer | download chunk | - |
| 8 | peer->dev | thumbnail request | 4 |

## 2. Config struct (120 bytes; sub 0 read / sub 1 set)

| off | size | field | role | value/range |
|---|---|---|---|---|
| 0x00 | u32 | nRecFileFormat | status | numeric format tag |
| 0x04 | u32 | nRecStatus | status | 0 idle / 1 recording |
| 0x08 | u32 | nRecMode | set | 0 off / 1 alarm / 2 schedule |
| 0x0c | u16 | nRecFrameW | set | width px |
| 0x0e | u16 | nRecFrameH | set | height px |
| 0x10 | u32 | nRecLong | set | clip length in **minutes** |
| 0x14 | u8 | bRecVoice | set | 0/1 |
| 0x15 | u8 | bRecLoop | set | 0/1 |
| 0x16 | u8 | bRecTag1 | caps | bit0 voice-memo, bit1 hide-size, bit2 hide-cap, bit3 hide-res |
| 0x17 | u8 | bRecTag2 | set | reserved |
| 0x18 | u32 | nPlayerStatus | status | 1 = player busy |
| 0x1c..0x6f | 7x3 u32 | RecSchData | set | record time-slot schedule (per-slot bits `TBD-hardware`) |
| 0x70 | u32 | SDCardSize | status | total **MB** (no-card observed 0) |
| 0x74 | u32 | SDCardFree | status | free **MB** |

- **SPEC-006-R001 (MUST).** Read (sub 0) MUST return the full 120-byte struct as a
  single control record; capacities MUST be reported in **MB**.
- **SPEC-006-R002 (MUST).** Set (sub 1) MUST apply only the setting fields, ignore
  the status fields, and answer with an updated sub-0 reply.
- **SPEC-006-R003 (SHOULD).** No-card SHOULD be reported as `SDCardSize = 0`
  (the `-1/-2/-3` sentinels are `TBD-hardware` and SHOULD NOT be required).

## 3. File list (sub 2)

- **SPEC-006-R004 (MUST).** The request MUST be empty (n = 0). The device MUST
  deliver the list as a reliable control datagram over type-3 frames (SPEC-002),
  not as a single type-1/2 record, whenever it exceeds one packet.
- **SPEC-006-R005 (MUST).** The datagram MUST be `{u32 type, u32 class=0x0f,
  u32 sub=2, u32 plen, u32 FileCnt}` followed by the file-list payload:
  `{u32 FileCnt, u32 Tag, u32 FileFormat}` + `FileCnt` entries of 108 (0x6c) bytes.
- **SPEC-006-R006 (MUST).** Entry layout: name (`YYYY-MM-DD_HH-MM-SS.avi`,
  NUL-terminated) at +0x00; index-DB path `1:/recdata.db` at +0x48; `u32 RecStart`
  (time_t, local wall clock) at +0x60; `u32 RecEnd` at +0x64; `u32 Size` in
  **bytes** at +0x68. Bytes +0x24..+0x47 are device-internal and MUST be ignored by
  a peer.
- **SPEC-006-R007 (MUST).** `RecEnd - RecStart` equals the clip length; with
  `nRecLong = 3` this is 180 s (confirming the minute unit).
- **SPEC-006-R008 (MUST).** A peer MUST reassemble all fragments to `dgtotal`
  before parsing; the first fragment holds exactly
  `floor((0x408 - 0x14 - 12) / 0x6c) = 9` entries, so stopping after fragment 0 is
  a defect.

## 4. Playback (sub 3 control, sub 5 frames)

- **SPEC-006-R009 (MUST).** Playback control is sub 3 with a 120-byte payload whose
  first u32 is the op: 2 delete (+0x0c name), 3 play (+0x04 start, +0x0c name),
  4 seek (+0x04 pos), 5 stop, 6 pause (+0x04 flag), 7 speed (+0x04 speed).
- **SPEC-006-R010 (MUST).** Playback frames MUST be streamed back as sub 5 over the
  reliable A/V channel, in the same format as live (SPEC-004).

## 5. Download (sub 6/7)

- **SPEC-006-R011 (MUST).** Download request (sub 6, n = 104): `char name[0x64]` +
  `u32 position`. Reply (sub 7): `char name[0x64]` + `u32 offset` + `u32 length` +
  `length` bytes. The transfer is client-driven: the peer re-requests with the next
  offset until it has covered the list `Size`.
- **SPEC-006-R012 (MUST).** A peer MUST use the list `Size`, not the AVI RIFF size
  field (which is an oversized placeholder), to determine completion.

## 6. Format (sub 4)

- **SPEC-006-R013 (MUST).** Format is an empty record (sub 4, n = 0), sent twice
  ~100 ms apart; progress is observed by polling sub 0. A quick format on a healthy
  card completes in a few seconds without a reboot or session drop.

## 7. Thumbnail (sub 8)

- **SPEC-006-R014 (`TBD-hardware`).** Thumbnail (sub 8, n = 4, payload
  `u32 (index<<16)`) returned nothing on the reference unit; treat as optional and
  report "unsupported" where not implemented.

## 8. Storage facts

- **SPEC-006-R015 (MUST).** Recordings MUST use the AVI container with file names
  `YYYY-MM-DD_HH-MM-SS.avi`; the list enumerates closed clips from the index DB
  (an in-progress clip appears only after it closes).
