# Control class 0x1a - device info and update trigger

Control class 0x1a carries a device-info read (sub 0) and an update trigger
(sub 3). Framing is the generic control command (type 1, see
[../60-control-commands.md](../60-control-commands.md)). Byte order little-endian;
offsets within the payload (record offset 0x1c + the value).

## Sub 0 - device info

Request: class 0x1a sub 0. The camera replies with a device-info record that
includes the firmware version and a short device/model token, plus name and
network fields. The firmware version decodes from a packed value (for example
`01 05 0c 00` = version 1.5.12). The camera also pushes this record unsolicited.

**Observed (2026-12-02):** the device-info reply carried the firmware version,
a device name, and the camera's IP / mask / gateway.

The model/version string reported here is the same one described in
[../11-uid-and-identity.md](../11-uid-and-identity.md).

## Sub 3 - update trigger (self-download by URL)

Sub 3 instructs the camera to fetch a firmware image **itself** over HTTP from a
URL handed to it. The payload is a fixed **0xcc (204) byte** structure:

| off | size | type | field | value |
|---|---|---|---|---|
| 0x00 | 1 | u8 | opcode | 0x01 = start download, 0x00 = query status |
| 0x01 | 3 | u8[3] | reserved | 0x00 |
| 0x04 | 0x98 | char | URL (NUL-terminated ASCII, up to 151 usable bytes) | the whole download URL |
| 0x9c | 0x30 | u8[0x30] | zero padding | 0x00 |

The URL field at offset 4 is a single NUL-terminated string (the complete
`http://host:port/path?...` URL); there are no separate host/port/path/id fields.
A sender should only emit this when the URL is non-empty (length >= 3).

Example start payload (URL `http://...`): `01 00 00 00` then the URL bytes
beginning at offset 4, zero-padded to 0xcc (see
[../../../specs/vectors/ota-trigger-start.hex](../../../specs/vectors/ota-trigger-start.hex)).

### Behaviour on the reference camera

On the reference camera (firmware 1.5.12), class 0x1a **sub 3 is accepted and
acknowledged but performs no action**: the device does not start a download for
this command (the symptom is "the camera ACKs but never fetches"). On this build
the implemented update paths are the **SD-card update** (see
[../72-sdcard-firmware-update.md](../72-sdcard-firmware-update.md)) and the
**chunked session-push** channel (see
[../82-chunked-session-push.md](../82-chunked-session-push.md)); the
online-self-download trigger is not wired. Whether other firmware builds in this
family act on sub 3 is `TBD-hardware`.

For a clean-room re-implementation: the payload layout above is the authoritative
on-wire format for the trigger; whether the device implements the self-download
behaviour is a product decision (`SPEC-007`).
