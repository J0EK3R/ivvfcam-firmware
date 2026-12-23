# Golden test vectors

Reproducible byte-level examples for the specs. `*.hex` files are annotated hex
dumps (comment lines start with `#`); `*.md` files describe computed values with
the algorithm so they can be regenerated independently.

| Vector | For |
|---|---|
| [search-request.hex](search-request.hex) | SPEC-001 LAN search request (20 bytes) |
| [reboot.hex](reboot.hex) | SPEC-005 reboot command (class 0x50) |
| [ack-frame.hex](ack-frame.hex) | SPEC-002 reliable-frame ACK (type 4) |
| [ota-trigger-start.hex](ota-trigger-start.hex) | SPEC-007 update-trigger payload (class 0x1a sub 3) |
| [ota-image.md](ota-image.md) | SPEC-007 OTA image crypto (key/IV + AES-256-CBC test block) |
| [rbl-header.md](rbl-header.md) | SPEC-007 RBL header offsets: reference-package field values + complete toy package |
| [password-hash.md](password-hash.md) | SPEC-003 password field (plain + hashed) |
| [ir-led-schedule.md](ir-led-schedule.md) | class 0x13 IR-LED weekly schedule |
| [version-code.md](version-code.md) | SPEC-007 model-string version code |

Notes:
- Session-id bytes in the `.hex` files are shown as `SS SS SS SS` (fill in the
  session id from the connect response, u32 little-endian).
- All values were produced by an independent re-implementation of the relevant
  algorithm (not transcribed by hand). Each `.md` vector states the algorithm so a
  reviewer can recompute it.
- Vectors that need a real-camera capture to be device-independent (e.g. a full
  search reply with a real UID) are marked `TBD-hardware` in their spec and are not
  included yet.
