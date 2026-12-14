# iVVFCam-Firmware

An open, clean-room documentation and specification set for the **iVVFCam**
Wi-Fi camera, and the future home of an independent (clean-room) firmware for
it.

The camera is a small battery-powered 2.4 GHz Wi-Fi camera built around a
**Beken BK7256** (RISC-V) system-on-chip. It is found on the market under
several model names and housings (bullet, cube, "mini" form factors). This
project targets the family that speaks the "TEG" P2P protocol on the local
network and is set up with the iVVFCam mobile app.

## Status

Phase 1: **documentation and specification only.** No firmware source has been
written yet. This repository assembles everything currently known about the
camera's wire protocol, on-device behaviour and hardware into:

- human-oriented **docs** (`docs/`) that explain what the device does, and
- normative **specifications** (`specs/`) with numbered requirements, byte
  tables, state machines and golden test vectors that a future firmware (or an
  independent client) can be built and tested against.

The choice of toolchain and the start of the firmware itself are deliberately
left to a later task (see `firmware/README.md`).

## Features of the documented device

- LAN-only operation: discovery, connection, live A/V and settings work with no
  cloud server reachable.
- UDP discovery (search/info) and a direct UDP session (connect, keepalive,
  control commands, A/V streaming with ACK/NAK reliability).
- Live video (MJPEG on the reference variant) plus audio (IMA-ADPCM), and SD-card
  recording, playback, download and management.
- Wi-Fi provisioning over an SD-card file and over the device access point.
- Firmware update over SD card and over the network session.

## Clean-room project

This is a clean-room project. Specifications are written from observed facts
only; implementation sessions work from the specifications, never from any
vendor binary. **Read [`CLEANROOM.md`](CLEANROOM.md) before contributing** - it
is binding. See also [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Documentation map

| Area | Entry point |
|---|---|
| Documentation index (protocol + hardware) | [`docs/README.md`](docs/README.md) |
| Glossary and conventions | [`docs/glossary.md`](docs/glossary.md) |
| Protocol documentation | [`docs/protocol/`](docs/protocol/) |
| Hardware documentation | [`docs/hardware/`](docs/hardware/) |
| Specifications (normative) | [`specs/README.md`](specs/README.md) |
| Golden test vectors | [`specs/vectors/`](specs/vectors/) |
| Conformance checklist | [`specs/conformance.md`](specs/conformance.md) |
| Clean-room question log | [`questions/README.md`](questions/README.md) |
| Future firmware | [`firmware/README.md`](firmware/README.md) |

## License

- Documentation and specifications: **CC BY 4.0**
- Future source code under `firmware/` (and scripts under `tools/`): **Apache-2.0**

See [`LICENSE`](LICENSE).
