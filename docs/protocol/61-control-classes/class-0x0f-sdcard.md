# Control class 0x0f - SD card, recording, playback

All SD-card operations use **control class 0x0f**; the sub-opcode selects the
operation. Framing is the generic control command (type 1) from
[../60-control-commands.md](../60-control-commands.md). Byte order little-endian;
offsets absolute within the 2TEG control record unless a "data offset" base is
given (data offset = payload byte, i.e. record offset 0x1c + the value).

## Sub-opcode map

| sub | direction | meaning | request n |
|---|---|---|---|
| 0 | both | read SD config + status | 0 |
| 1 | client -> cam | set SD / record config | 120 |
| 2 | both | list recorded files | 0 |
| 3 | client -> cam | playback stream control (op in payload) | 120 |
| 4 | client -> cam | format SD card | 0 |
| 5 | cam -> client | playback frame data | - |
| 6 | client -> cam | download recorded file | 104 |
| 7 | cam -> client | download data chunk | - |
| 8 | client -> cam | request recording thumbnail | 4 |

## 1. Read / set config (sub 0 read, sub 1 set)

Both carry the same **120-byte config struct**:

| off | size | type | field | role | meaning |
|---|---|---|---|---|---|
| 0x00 | 4 | u32 | nRecFileFormat | status | numeric format tag (not the file extension; on-card container is `.avi`) |
| 0x04 | 4 | u32 | nRecStatus | status | 0 = idle, 1 = recording |
| 0x08 | 4 | u32 | nRecMode | setting | 0 = off, 1 = alarm/event, 2 = schedule |
| 0x0c | 2 | u16 | nRecFrameW | setting | record width (px) |
| 0x0e | 2 | u16 | nRecFrameH | setting | record height (px) |
| 0x10 | 4 | u32 | nRecLong | setting | clip length in **minutes** per file |
| 0x14 | 1 | u8 | bRecVoice | setting | record audio (0/1) |
| 0x15 | 1 | u8 | bRecLoop | setting | loop / overwrite when full (0/1) |
| 0x16 | 1 | u8 | bRecTag1 | caps | bit0 voice-memo, bit1 hide-size, bit2 hide-capacity, bit3 hide-resolution |
| 0x17 | 1 | u8 | bRecTag2 | setting | reserved / second tag byte |
| 0x18 | 4 | u32 | nPlayerStatus | status | 1 = player busy (read-only) |
| 0x1c | 3x4 | u32[3] | RecSchData day 0 | setting | record time-slot schedule, day 0 |
| 0x28 | 3x4 | u32[3] | RecSchData day 1 | setting | record time-slot schedule, day 1 |
| 0x34 | 3x4 | u32[3] | RecSchData day 2 | setting | day 2 |
| 0x40 | 3x4 | u32[3] | RecSchData day 3 | setting | day 3 |
| 0x4c | 3x4 | u32[3] | RecSchData day 4 | setting | day 4 |
| 0x58 | 3x4 | u32[3] | RecSchData day 5 | setting | day 5 |
| 0x64 | 3x4 | u32[3] | RecSchData day 6 | setting | day 6 |
| 0x70 | 4 | u32 | SDCardSize | status | total capacity in **MB** |
| 0x74 | 4 | u32 | SDCardFree | status | free capacity in **MB** |

Total = 120 (0x78) bytes.

Notes:

- The 0x1c..0x6f block is a **7-day x 3-word record time-slot schedule** (when
  the camera may record). It is **independent of the IR-LED schedule** (that is
  class 0x13, see [class-0x13-ir-led.md](class-0x13-ir-led.md)). `nRecMode = 2`
  ("schedule") selects this record schedule. The per-word bit meaning is not yet
  resolved (`TBD-hardware`; both sampled cameras read it all-`0xFFFFFFFF` = "record
  in every slot").
- To change a setting: read sub 0, modify the setting fields, send the full
  120-byte struct back as **sub 1**. The device ignores the status fields on a
  set and answers with an updated sub-0 reply.
- **Capacity unit = MB** (observed: a ~32 GB card reported 30434 / 29315).
  **No-card state** was observed as `SDCardSize = 0, SDCardFree = 0` on one unit.
  The signed `-1` (no card) / `-2` (needs format) / `-3` (formatting) sentinels
  were **not** observed on the sampled units and remain `TBD-hardware`.

**Delivery:** the 120-byte config fits one packet, so sub 0 is returned as a
single type-1 control record (the camera may also send an empty type-2 ACK for
the same class/sub; take the n = 120 record).

## 2. File list (sub 2)

**Request:** class 0x0f sub 2 with **n = 0 (empty payload)**. There is no date,
index, page or channel parameter - the request differs from the sub-0 read only
in the sub value. A client should re-send the request about once per second and
keep heartbeating until the reply is complete (resend-until-received).

**Delivery:** a real list (even ~13 entries) exceeds one packet and is delivered
as **reliable type-3 frames carrying a control datagram** (channel 1), which must
be ACKed. See [../20-transport.md](../20-transport.md) for the reliable-frame
header and reassembly; a probe that sends sub 2 once and only scans type-1/2
records collects 0 bytes from a camera that has recordings.

The concatenated datagram (`dgtotal` bytes) is a control datagram:

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | u32 | type (1) |
| 0x04 | 4 | u32 | class (0x0f) |
| 0x08 | 4 | u32 | sub (2) |
| 0x0c | 4 | u32 | reply payload length (`plen` = dgtotal - 0x14) |
| 0x10 | 4 | u32 | FileCnt |
| 0x14 | plen | bytes | file-list payload (below) |

File-list payload:

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | u32 | FileCnt (entry count) |
| 0x04 | 4 | u32 | Tag (observed 1) |
| 0x08 | 4 | u32 | FileFormat (numeric tag, observed 1) |
| 0x0c | FileCnt*0x6c | entries | 108-byte entries (below), then trailing pad |

Entry (108 = 0x6c bytes):

| off | size | type | meaning |
|---|---|---|---|
| +0x00 | ~36 | char | name, `YYYY-MM-DD_HH-MM-SS.avi`, NUL-terminated |
| +0x48 | ~24 | char | index-DB path `1:/recdata.db`, NUL-terminated |
| +0x60 | 4 | u32 | RecStart (time_t, camera local wall clock) |
| +0x64 | 4 | u32 | RecEnd (time_t); RecEnd - RecStart = clip length |
| +0x68 | 4 | u32 | Size in **bytes** |

Bytes +0x24..+0x47 are device-internal and constant across entries; ignore them.

**First-fragment entry count / the "only 9" boundary.** The whole list is one
datagram; the reliable layer splits it into fragments of at most 0x408 (1032)
bytes. Fragment 0 holds `0x14` (control header) + 1012 payload bytes = a 12-byte
list header + `floor((0x408 - 0x14 - 12) / 0x6c) = floor(1000 / 108) = 9`
complete entries + a partial 10th. A client that stops after fragment 0 decodes
only 9 entries while the header `FileCnt` declares the true (larger) count. The
fix is to reassemble all fragments to `dgtotal` (see transport doc), then parse
`FileCnt = (plen - 12) / 0x6c` entries.

**Observed (2026-12-09):**
- A 6-recording list: names `YYYY-MM-DD_HH-MM-SS.avi`, each clip RecEnd-RecStart
  = 180 s while `nRecLong = 3`, confirming **nRecLong is in minutes**. `Size` was
  ~45000 for a ~44 KB clip, confirming **bytes**. `RecStart` decoded as UTC reads
  the camera's local wall clock (no timezone applied) and matches the file name.
- A 67-recording list: 8 fragments, `dgtotal` 7276, `FileCnt` 67, fragment 0 held
  9 entries - exactly the boundary above. The camera sent all fragments up front
  and re-sent the whole set (new frame id each time) until ACKed.

The list enumerates the recording index DB (`1:/recdata.db`); a clip currently
being written appears only after it closes.

## 3. Playback (sub 3 control, sub 5 frames)

Playback control is class 0x0f sub 3 with a **120-byte** payload whose first u32
is an inner op:

| op (payload+0x00) | meaning | extra payload |
|---|---|---|
| 2 | delete a recording | +0x0c name[0x24] |
| 3 | start playback of a file | +0x04 u32 start, +0x0c name[0x24] |
| 4 | seek to position | +0x04 u32 pos |
| 5 | stop playback | - |
| 6 | pause / resume | +0x04 int flag (non-zero = pause) |
| 7 | set play speed | +0x04 int speed |

Playback runs over the same session; the camera streams frames back as class
0x0f **sub 5**, feeding the same A/V receive pipeline as live (reliable channel
2). **Observed (2026-12-09):** playback of a recording streamed MJPEG frames over
the reliable channel at ~12-13 fps, like live; stop with op 5.

Delete-all is not a dedicated op; files are deleted one at a time (op 2).

## 4. Download (sub 6 request, sub 7 chunks)

Request: class 0x0f sub 6, n = 104 (0x68):

| off | size | type | meaning |
|---|---|---|---|
| +0x00 | 0x64 | char | file name |
| +0x64 | 4 | u32 | resume / position argument |

Reply: class 0x0f **sub 7** chunks (observed as a type-1 control record). Each
chunk is a header + data:

| off | size | type | meaning |
|---|---|---|---|
| +0x00 | 0x64 | char | echoed file name |
| +0x64 | 4 | u32 | file offset |
| +0x68 | 4 | u32 | chunk length |
| +0x6c | len | bytes | file bytes |

**Observed (2026-12-09):** download is client-driven and chunked: the first chunk
is offset 0, length 896, with the AVI `RIFF....AVI ` header at the start. The
client re-sends sub 6 with the next offset (offset += length) until it has covered
the file's `Size` from the list. **Note:** the AVI RIFF size field is an oversized
placeholder (~51 MB); use the list `Size`, not the RIFF header, for the real
length / completion.

## 5. Thumbnail (sub 8)

Request: class 0x0f sub 8, n = 4, payload `u32 (index << 16)` (index clamped to a
small range). **Observed (2026-12-09):** the reference camera returned **no** sub-8
reply and no image - treat thumbnail (sub 8) as **unsupported** on this build
(`TBD-hardware` for other builds).

## 6. Format (sub 4)

An **empty** control record: class 0x0f sub 4, n = 0 (28-byte record), sent twice
~100 ms apart. There is no payload. Progress is observed by polling sub 0.

**Observed (2026-12-09, destructive test):** format completed in under ~2 s (quick
format); `SDCardFree` jumped back to the full `SDCardSize`; no reboot and no
session drop; `nRecStatus` stayed 1 and recording resumed. The `-1/-2/-3` status
sentinels did not appear during a quick format of a healthy card.

## Container and storage facts

- On-card recording container is **AVI** (`.avi`); file names are
  `YYYY-MM-DD_HH-MM-SS.avi`. `nRecFileFormat` / `FileFormat` are numeric tags, not
  the extension.
- The SD card is a FatFs volume (drive `1:`), shared with the firmware-update and
  Wi-Fi-provisioning file paths (see
  [../71-sdcard-provisioning.md](../71-sdcard-provisioning.md) and
  [../72-sdcard-firmware-update.md](../72-sdcard-firmware-update.md)).
