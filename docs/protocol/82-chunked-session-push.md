# 82 - Chunked session-push update channel

Besides the SD-card update ([72-sdcard-firmware-update.md](72-sdcard-firmware-update.md))
and the online self-download ([80-firmware-update-online.md](80-firmware-update-online.md)),
the device family supports an update delivered as **chunked messages pushed over
the network**, on its own dedicated channel (separate from the `2TEG` control
commands). Byte order little-endian.

## Message format

Each message:

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 2 | u16 | magic = 0xda95 (else the message is dropped as a header error) |
| 0x02 | 2 | u16 | sub-opcode (below) |
| 0x04 | 4 | u32 | body length (must equal received length minus 8) |
| 0x08 | .. | bytes | body (chunk data or session parameters) |

### Sub-opcodes

| sub-opcode | meaning |
|---|---|
| 0xdaa5 | START: open/erase the update partition, begin a session |
| 0xa0dd | DATA: write the body chunk to the update partition (acknowledged) |
| 0xaadd | END: finalise the session (flush), then reboot to apply |

## Target and recovery

These write the **same update/download partition** as the SD-card update path; the
bootloader validates and applies the staged image on reboot. The same recovery
picture applies: only the update partition is written by the running application,
and the per-device entries and bootloader are untouched (see
[81-ota-image-format.md](81-ota-image-format.md)).

## Status on the reference camera

The device-side writer for this channel is present and installed at boot on the
reference firmware, listening on its own channel. Whether a given controller/client
actually drives this channel for this camera variant is a client-side question and
was not exercised on hardware here (`TBD-hardware`). The image fed over this channel
is the same packaged RBL container as the other paths.
