# 11 - UID and device identity

## UID

The camera is identified by a **UID** string. There is no checksum inside the UID
string itself. No account is required to add or use a camera; the UID can be
obtained from a QR code, entered manually, or taken from a discovery reply.

Common accepted forms:

- A `-`-separated form with at least three parts, each longer than three
  characters (for example `AAAA-123456-BBBB`). The middle field encodes the
  camera's Wi-Fi MAC.
- A compact prefixed form beginning with a fixed vendor prefix and `_`-separated
  groups.

Very short strings (fewer than ~10 characters) are not valid UIDs.

Several short device-family prefixes select the "mini" camera family that uses
its own access point at `192.168.10.1` for provisioning. The reference camera
belongs to this mini family.

**Observed (2026-12-02):** a real camera reported a UID of the form
`<prefix><id>-<12-hex-MAC>-<suffix>`, and its Wi-Fi MAC was embedded in the
middle field of the UID.

## Device-type code

The device-info response (UDP 17900, see [10-discovery.md](10-discovery.md))
carries a **device-type byte** at payload offset 0x0a. The reference camera
reports device type **0x88** (a battery mini-camera variant).

The live-session media-parameters response reports a richer device-type value
(observed `0x10042` for the 640x480 variant), together with channel counts,
resolution, frame rate and codec identifiers - see [50-media.md](50-media.md).

## Model / version string

The device reports a single **model string** that encodes its firmware version
and a short device tag, for example of the form `"<version> <token> <tag>"`
(a space-separated version like `1.5.12`, a short middle token, and a device
tag). This string is reported:

- in the UDP-17900 device-info response, in a fixed 16-byte slot at payload
  0x24..0x33 followed by a `,` delimiter (see [10-discovery.md](10-discovery.md));
- in the device-info control reply (control class 0x1a sub 0, see
  [61-control-classes/class-0x1a-update.md](61-control-classes/class-0x1a-update.md)).

Field-budget consequence: because the on-wire slot is 16 bytes and the responder
appends a comma and a terminator, the model text itself must be at most 14 bytes
(`len(model) + 1 comma + 1 terminator <= 16`).

**Observed (2026-12-02):** the reference camera's model string began with firmware
version `1.5.12`. The online-update version encoding derived from it is
documented in [80-firmware-update-online.md](80-firmware-update-online.md).

## Identity fields are broadcast

The search reply (`1TEG` 0x000c) exposes the UID, the LAN IP, the session port
and (when the camera is server-logged-in) the server-id fields to anyone on the
LAN. Treat the UID and these fields as visible on the local network.
