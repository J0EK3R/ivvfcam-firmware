# 60 - Control commands

Control commands are `2TEG` records (see [20-transport.md](20-transport.md)).
A command is a **type-1** record; a reply is a **type-2** record with the same
class and sub. The camera may also originate type-1 records (unsolicited state
pushes). Byte order little-endian; offsets absolute within the record.

## Control command framing (type 1)

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | char[4] | `"2TEG"` |
| 0x04 | 2 | u16 | type = 1 |
| 0x06 | 2 | u16 | record length minus 8 = 0x14 + n |
| 0x08 | 4 | u32 | session id |
| 0x0c | 4 | u32 | **class** |
| 0x10 | 4 | u32 | **sub** |
| 0x14 | 4 | u32 | **n** (payload length) |
| 0x18 | 4 | u32 | 0 |
| 0x1c | n | bytes | payload |

So the full record is `8 + 0x14 + n = 0x1c + n` bytes. An empty command (n = 0)
is 28 bytes.

Replies come back as type 2 with the same class/sub (the payload-carrying record
has n > 0; the camera may also send an empty type-2 acknowledgement for the same
class/sub, which a client should skip in favour of the n > 0 record).

## Master class table

Classes seen on the session. Classes covered in detail have their own page under
[61-control-classes/](61-control-classes/); the rest are listed with their role
and marked by confidence. (Classes not needed for a minimal implementation are
summarised here; several are planned for later detailing.)

| class | role | detail / confidence |
|---|---|---|
| 0x00 | live media on/off and media-parameters reply | [50-media.md](50-media.md) |
| 0x01 | talk (two-way audio) on/off | [50-media.md](50-media.md) |
| 0x02 | heartbeat / keepalive | [30-connection.md](30-connection.md) |
| 0x0d | alarm / battery push | battery state pushed by the camera |
| 0x0e | Wi-Fi (scan list / config) | camera pushes a nearby-network list |
| 0x0f | SD card / recording / playback | [61-control-classes/class-0x0f-sdcard.md](61-control-classes/class-0x0f-sdcard.md) |
| 0x10 | video encode parameters (resolution/fps/bitrate) | 20-byte payload |
| 0x11 | codec lock | 8-byte payload |
| 0x12 | manage password | set-password payload |
| 0x13 | IR-LED schedule + IR-cut state | [61-control-classes/class-0x13-ir-led.md](61-control-classes/class-0x13-ir-led.md) |
| 0x15 | time: NTP config (sub 1), time sync (sub 2) | 32-byte time payload |
| 0x16 | e-mail | not detailed |
| 0x17 | FTP | not detailed |
| 0x18 | DDNS | not detailed |
| 0x19 | user list | not detailed |
| 0x1a | device info / update trigger | [61-control-classes/class-0x1a-update.md](61-control-classes/class-0x1a-update.md) |
| 0x1b | user data | not detailed |
| 0x1c | schedules | not detailed |
| 0x1d | music | not detailed |
| 0x1e | upload | not detailed |
| 0x1f | CGI over the session | 0x328-byte path payload (for HTTP-capable variants) |
| 0x20 | pet feeder | not detailed |
| 0x21 | cloud | not detailed |
| 0x22 | sleep mode | sleep request |
| 0x24 / 0x25 | door / "FHQ" devices | other device families |
| 0x50 | reboot | [61-control-classes/class-0x50-reboot.md](61-control-classes/class-0x50-reboot.md) |

### Time sync (class 0x15 sub 2)

32-byte payload (sent on LAN connect):

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | u32 | year |
| 0x04 | 4 | u32 | month |
| 0x08 | 4 | u32 | day |
| 0x0c | 4 | u32 | hour |
| 0x10 | 4 | u32 | minute |
| 0x14 | 4 | u32 | second |
| 0x18 | 4 | u32 | time_t (seconds) |
| 0x1c | 4 | u32 | 0 |

## Unsolicited pushes

The camera sends type-1 records for state updates without a request, e.g. battery
(class 0x0d), device info (class 0x1a), IR-cut state (class 0x13) and the Wi-Fi
scan list (class 0x0e). A client should accept these as background traffic.

## Validation (for a re-implementation)

- Reject a control record whose declared length (0x06) does not match `0x14 + n`.
- An unknown class/sub should be acknowledged without side effects (the reference
  device accepts and ACKs unimplemented classes/subs without acting on them).
- Bounds-check the payload against the record length before reading fields.
