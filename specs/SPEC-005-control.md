# SPEC-005 - Control command dispatcher

Normative control-command framing and dispatch. Background:
[../docs/protocol/60-control-commands.md](../docs/protocol/60-control-commands.md).
Byte order little-endian; offsets absolute within the record.

## 1. Framing

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | char[4] | `"2TEG"` |
| 0x04 | 2 | u16 | type = 1 (command) / 2 (response) |
| 0x06 | 2 | u16 | record length minus 8 = 0x14 + n |
| 0x08 | 4 | u32 | session id |
| 0x0c | 4 | u32 | class |
| 0x10 | 4 | u32 | sub |
| 0x14 | 4 | u32 | n (payload length) |
| 0x18 | 4 | u32 | 0 |
| 0x1c | n | bytes | payload |

- **SPEC-005-R001 (MUST).** The device MUST reject (ignore) a control record whose
  length field at 0x06 does not equal `0x14 + n`, and MUST bounds-check every field
  read against the record length.
- **SPEC-005-R002 (MUST).** The device MUST validate the session id against an
  active session before acting on a command.
- **SPEC-005-R003 (MUST).** A reply MUST use type 2 with the same class and sub as
  the request; the payload-bearing reply has n > 0 (an empty type-2 ack MAY also be
  sent).
- **SPEC-005-R004 (MUST).** An unknown or unimplemented class/sub MUST be handled
  without side effects (accept/acknowledge, no action) and MUST NOT crash or leak
  memory.

## 2. Class/sub table (normative subset)

| class | sub | direction | payload | meaning | detail |
|---|---|---|---|---|---|
| 0x00 | 1 | peer->dev | u32 channel, u32 mask | live media on/off | SPEC-004 |
| 0x00 | 0x0b | dev->peer | media params | media-parameters response | SPEC-004 |
| 0x01 | 0/1 | peer->dev | none | talk on/off | SPEC-004 |
| 0x02 | 0 | both | u32 0, u16 counter, u16 0 | heartbeat | SPEC-003 |
| 0x0f | 0..8 | both | see SPEC-006 | SD card / recording | SPEC-006 |
| 0x10 | 1 | peer->dev | 20 bytes | video encode params | - |
| 0x11 | 1 | peer->dev | 8 bytes | codec lock | - |
| 0x12 | - | peer->dev | manage-password payload | set manage password | SPEC-008 |
| 0x13 | 1/2 | both | 40 bytes | IR-LED schedule + IR-cut state | [../docs/protocol/61-control-classes/class-0x13-ir-led.md](../docs/protocol/61-control-classes/class-0x13-ir-led.md), vector [vectors/ir-led-schedule.md](vectors/ir-led-schedule.md) |
| 0x15 | 1/2 | peer->dev | 32 bytes (sub 2) | NTP config / time sync | below |
| 0x1a | 0/3 | both | see below | device info / update trigger | SPEC-007 |
| 0x22 | - | peer->dev | sleep payload | sleep request | SPEC-008 |
| 0x50 | 0 | peer->dev | none | reboot | below |

Classes 0x0d (battery/alarm push), 0x0e (Wi-Fi scan push), 0x16 e-mail, 0x17 FTP,
0x18 DDNS, 0x19 users, 0x1b user data, 0x1c schedules, 0x1d music, 0x1e upload,
0x1f CGI-over-session, 0x20 feeder, 0x21 cloud, 0x24/0x25 other families are listed
for completeness; their payloads are `TBD-hardware` for this spec phase.

### Time sync (class 0x15 sub 2), 32-byte payload

`u32 year, u32 month, u32 day, u32 hour, u32 minute, u32 second, u32 time_t, u32 0`.

- **SPEC-005-R005 (MUST).** The device MUST accept a time sync on class 0x15 sub 2
  and set its clock; the peer sends it on LAN connect.

### Reboot (class 0x50 sub 0)

- **SPEC-005-R006 (MUST).** The device MUST reboot on class 0x50 sub 0, n = 0; the
  peer sends it twice ~200 ms apart. Vector [vectors/reboot.hex](vectors/reboot.hex).

### Unsolicited pushes

- **SPEC-005-R007 (MUST).** The device MAY push type-1 records for battery (0x0d),
  device info (0x1a), IR state (0x13) and Wi-Fi scan (0x0e); a peer MUST tolerate
  unsolicited pushes.

## 3. Validation summary

- **SPEC-005-R008 (MUST).** Length, session and bounds checks (R001-R002) MUST be
  applied before any class-specific parsing.
