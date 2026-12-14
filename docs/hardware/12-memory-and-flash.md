# 12 - Memory and flash

High-level flash/storage organisation of the reference camera. Exact partition
sizes and offsets are **not** published here (`TBD-hardware`); the structure below
is what the update and storage behaviour imply.

## Flash regions (logical)

| Region | Role |
|---|---|
| Bootloader | runs first; validates and applies a staged update image on boot |
| Application | the running firmware (a single slot - **no A/B application slot**) |
| Update / download (staging) | where a new packaged image is written before it is applied on reboot |
| Persistent config (key/value) | named settings: UID, P2P server list / password, camera password, Wi-Fi SSID/key/tag, IR-LED setting, ... |
| Backup UID | a backup copy of the device UID |
| RF calibration | radio calibration data |

## Update scope

An application update (SD card, online self-download, or chunked session push)
writes **only** the update/download staging region; the bootloader copies the
validated image into the application partition on the next boot. The bootloader,
persistent-config, backup-UID and RF-calibration regions are **not** touched by an
application-only update. See
[../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md) and
[../protocol/72-sdcard-firmware-update.md](../protocol/72-sdcard-firmware-update.md).

## RAM

The RISC-V application runs under FreeRTOS with the network stack, FatFs and the
media pipeline resident. A concrete RAM/CPU budget derived from observed behaviour
is collected in [../../specs/SPEC-010-platform-requirements.md](../../specs/SPEC-010-platform-requirements.md)
(planned for a later phase).

## SD card

The SD card is a FAT volume (FatFs drive `1:`), used for recordings, the `upk/`
update directory, the `wifi.txt` provisioning file and a few factory/test files.
See [15-sdcard-hardware.md](15-sdcard-hardware.md).

## Open items (`TBD-hardware`)

- Flash chip size and the exact partition table (offsets/sizes).
- Whether the persistent config and backup-UID survive every update path as
  assumed (confirm by reading identity back after an update).
