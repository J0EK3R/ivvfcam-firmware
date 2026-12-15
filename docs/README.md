# iVVFCam documentation

This is the explanatory documentation for the iVVFCam camera: what the device
does and how it behaves on the wire and in hardware. For the normative,
build-against rules see the specifications in [`../specs/`](../specs/).

Start with the [glossary](glossary.md) for terms, units and byte-order
conventions, then read in the order below.

## Protocol

| # | Page | Scope |
|---|---|---|
| 00 | [protocol/00-overview.md](protocol/00-overview.md) | Layered model, ports, LAN-only vs cloud |
| 10 | [protocol/10-discovery.md](protocol/10-discovery.md) | UDP discovery: search and info responses |
| 11 | [protocol/11-uid-and-identity.md](protocol/11-uid-and-identity.md) | UID format, device-type codes, identity fields |
| 20 | [protocol/20-transport.md](protocol/20-transport.md) | Session record layer, record types, reliability |
| 30 | [protocol/30-connection.md](protocol/30-connection.md) | Connect handshake, link modes, keepalive, teardown |
| 40 | [protocol/40-authentication.md](protocol/40-authentication.md) | Credential model, password field, security remarks |
| 50 | [protocol/50-media.md](protocol/50-media.md) | A/V fragment format, codecs, reassembly, pacing |
| 60 | [protocol/60-control-commands.md](protocol/60-control-commands.md) | Control framing and the command-class table |
| 61 | [protocol/61-control-classes/](protocol/61-control-classes/) | One page per control class group |
| 70 | [protocol/70-sdcard-and-recording.md](protocol/70-sdcard-and-recording.md) | Card layout, record schedule, file list, container |
| 71 | [protocol/71-sdcard-provisioning.md](protocol/71-sdcard-provisioning.md) | Wi-Fi provisioning file on the SD card |
| 72 | [protocol/72-sdcard-firmware-update.md](protocol/72-sdcard-firmware-update.md) | Firmware update package on the SD card |
| 80 | [protocol/80-firmware-update-online.md](protocol/80-firmware-update-online.md) | Online update check and download |
| 81 | [protocol/81-ota-image-format.md](protocol/81-ota-image-format.md) | Update image container and validation |
| 82 | [protocol/82-chunked-session-push.md](protocol/82-chunked-session-push.md) | Chunked session-push update channel |
| 90 | [protocol/90-state-and-records.md](protocol/90-state-and-records.md) | Persistent records, runtime state, sleep, password store |
| 99 | [protocol/99-open-points.md](protocol/99-open-points.md) | Unresolved items and how to verify them |

The control classes covered in detail under `61/`:

| Class | Page |
|---|---|
| 0x0f (SD card) | [protocol/61-control-classes/class-0x0f-sdcard.md](protocol/61-control-classes/class-0x0f-sdcard.md) |
| 0x13 (IR-LED schedule) | [protocol/61-control-classes/class-0x13-ir-led.md](protocol/61-control-classes/class-0x13-ir-led.md) |
| 0x1a (device info / update) | [protocol/61-control-classes/class-0x1a-update.md](protocol/61-control-classes/class-0x1a-update.md) |
| 0x50 (reboot) | [protocol/61-control-classes/class-0x50-reboot.md](protocol/61-control-classes/class-0x50-reboot.md) |

## Hardware

| # | Page | Scope |
|---|---|---|
| 00 | [hardware/00-overview.md](hardware/00-overview.md) | Product, variants, block diagram, reference version |
| 10 | [hardware/10-board.md](hardware/10-board.md) | PCB description, components, connectors, photos |
| 11 | [hardware/11-soc-bk7256.md](hardware/11-soc-bk7256.md) | SoC facts, core, boot flow, SDK generation |
| 12 | [hardware/12-memory-and-flash.md](hardware/12-memory-and-flash.md) | Flash layout, partitions, persistent storage |
| 15 | [hardware/15-sdcard-hardware.md](hardware/15-sdcard-hardware.md) | SD interface, supported cards, observed behaviour |
| 17 | [hardware/17-debug-and-flashing.md](hardware/17-debug-and-flashing.md) | Flash routes, recovery, debug pads |
| 20 | [hardware/20-hardware-test-results.md](hardware/20-hardware-test-results.md) | Observed behaviour on the real camera |
| 21 | [hardware/21-hardware-test-plan.md](hardware/21-hardware-test-plan.md) | Prioritized tests to close the TBD-hardware gaps |
| 22 | [hardware/22-stage1-bringup.md](hardware/22-stage1-bringup.md) | Step-by-step stage-1 bring-up / safety runbook (UART, backup, first flash) |
| - | [hardware/firmware-versions.md](hardware/firmware-versions.md) | Reference firmware version metadata and hashes |

Hardware docs 13 (sensor/ISP), 14 (audio) and 16 (Wi-Fi/power) are planned for a
later phase (they need a deeper teardown and measurements).

## Conventions

- Byte order is **little-endian** unless a field is explicitly marked **BE**
  (big-endian / network order).
- Packet offsets are **absolute within the record** (byte 0 = first byte of the
  record) unless a different base is stated.
- "Observed on the device" means the behaviour was seen on a real camera on the
  local network; items not yet confirmed on hardware are marked `TBD-hardware`
  or listed in [protocol/99-open-points.md](protocol/99-open-points.md).
