# 17 - Debug and flashing

## Flashing routes (from software behaviour)

| Route | Notes |
|---|---|
| SD card (`upk/*.bin`) | the most reliable route; writes a staged image, reboots, bootloader applies. See [../protocol/72-sdcard-firmware-update.md](../protocol/72-sdcard-firmware-update.md). |
| Online self-download (class 0x1a sub 3) | camera fetches an image over HTTP; **accepted but not acted upon on the reference build**. See [../protocol/80-firmware-update-online.md](../protocol/80-firmware-update-online.md). |
| Chunked session push (0xda95) | network push to a dedicated channel; device-side writer present. See [../protocol/82-chunked-session-push.md](../protocol/82-chunked-session-push.md). |
| Wired (UART / SoC loader) | the Beken BK7256 has a wired flashing path over its UART1 with the Beken download tool; the UART pads are **not yet identified** on this board (`TBD-hardware`). Write only from physical `0x011000` upwards so the camera's bootloader stays in place. |

All software routes stage the image in the update partition and let the bootloader
apply it on reboot (recovery picture in
[../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md)).

## Boot-mode / debug pads

- A **reset** action exists (hold the reset key until the indicator changes) and
  returns the camera to defaults, including the default password `8888`.
- UART TX/RX boot-log pads were not identified on the photos; identifying them is
  the prerequisite for a wired boot log and a wired flash/backup. `TBD-hardware`.

## Console and serial download (SoC level)

| item | value |
|---|---|
| console / download UART | SoC UART1: GPIO11 = TX (camera output), GPIO10 = RX (camera input) |
| logic level | 3.3 V (never connect 5 V TTL) |
| console framing | 115200 baud, 8N1, no flow control (SDK default) |
| serial download | Beken download protocol on the same UART1: the host tool sends its link-check request repeatedly while the camera is reset/power-cycled; the bootloader answers within a short window after reset and then accepts read/erase/write commands at a raised baud rate. Full flash read-back is done with the same tool (read 0x000000..0x3FFFFF, 4 MiB). |
| identifying lines in the log | `ARMINO Version: v1.5.0`, `armino rev: ...`, `armino soc id: ...`, flash `id=0x...` |
| CPU1 log | also on UART1, lines marked `cpu1`; the console command line is on the same port |
| public host tool | Beken `BKFIL` flash tool (Windows), port "UART1"; public Beken download area `dl.bekencorp.com/tools/flash/` |

These are SoC/SDK-level facts; the mapping to board pads, the presence of the
download handler in the camera's bootloader and the exact handshake timing are
`TBD-hardware` (test T2 in [21-hardware-test-plan.md](21-hardware-test-plan.md)).

## Recovery

- A software update only fills the staging partition; a bad image is rejected by
  the bootloader, which keeps the running application. The usual failure is "stays
  on the old firmware", not a dead device.
- There is **no A/B application slot**, so a power loss during the bootloader's
  in-place apply, or a validly-packaged but broken application, would need the
  wired path to recover - which is why identifying the UART pads matters before any
  custom flashing.

## Custom image caveat

A custom image must be encrypted with the key the bootloader expects. Whether a
self-packaged image using the packager default key boots on real hardware is
**unconfirmed** (`TBD-hardware`); flash a stock image first (no key risk). See
[../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md) and
`SPEC-007`.
