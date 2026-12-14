# 17 - Debug and flashing

## Flashing routes (from software behaviour)

| Route | Notes |
|---|---|
| SD card (`upk/*.bin`) | the most reliable route; writes a staged image, reboots, bootloader applies. See [../protocol/72-sdcard-firmware-update.md](../protocol/72-sdcard-firmware-update.md). |
| Online self-download (class 0x1a sub 3) | camera fetches an image over HTTP; **accepted but not acted upon on the reference build**. See [../protocol/80-firmware-update-online.md](../protocol/80-firmware-update-online.md). |
| Chunked session push (0xda95) | network push to a dedicated channel; device-side writer present. See [../protocol/82-chunked-session-push.md](../protocol/82-chunked-session-push.md). |
| Wired (UART / SoC loader) | the Beken BK7256 has a wired flashing path; the UART pads are **not yet identified** on this board (`TBD-hardware`). |

All software routes stage the image in the update partition and let the bootloader
apply it on reboot (recovery picture in
[../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md)).

## Boot-mode / debug pads

- A **reset** action exists (hold the reset key until the indicator changes) and
  returns the camera to defaults, including the default password `8888`.
- UART TX/RX boot-log pads were not identified on the photos; identifying them is
  the prerequisite for a wired boot log and a wired flash/backup. `TBD-hardware`.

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
