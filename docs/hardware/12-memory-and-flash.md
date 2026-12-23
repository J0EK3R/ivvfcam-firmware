# 12 - Memory and flash

Flash/storage organisation of the reference camera. The normative version of this
page (with requirement IDs) is
[../../specs/SPEC-010-platform-requirements.md](../../specs/SPEC-010-platform-requirements.md).

## Flash chip

4 MiB serial NOR flash (the partition table ends exactly at `0x400000`). Vendor and
JEDEC id are `TBD-hardware` (the firmware prints the id on the UART at start-up).

## Partition table

Physical flash addresses (byte offset into the flash chip). Sizes in hex and KiB.

| name | start | size | KiB | end (exclusive) | role |
|---|---|---|---|---|---|
| bootloader | `0x000000` | `0x011000` | 68 | `0x011000` | runs first; validates and applies a staged update image on boot |
| app | `0x011000` | `0x1CB000` | 1836 | `0x1DC000` | CPU0 application - single slot, **no A/B** |
| app1 | `0x1DC000` | `0x077000` | 476 | `0x253000` | CPU1 application |
| download | `0x253000` | `0x187000` | 1564 | `0x3DA000` | update staging: a new packaged image is written here before it is applied on reboot |
| user data | `0x3DA000` | `0x024000` | 144 | `0x3FE000` | persistent key/value store (8 KiB environment at `0x3EB000`) and the backup-UID record (sector `0x3E9000`) |
| RF calibration | `0x3FE000` | `0x001000` | 4 | `0x3FF000` | radio calibration data |
| network info | `0x3FF000` | `0x001000` | 4 | `0x400000` | factory network parameters (MAC) |

The table equals the default 4 MiB `bk7256` partition table of the public Beken
Armino SDK.

## Code partitions: physical vs. CPU addresses

Code partitions (bootloader, app, app1) are stored in 34-byte blocks: 32 bytes of
code followed by a 2-byte CRC-16. The CPU sees the code without the CRC bytes, so
CPU address = physical address x 32 / 34:

| item | physical | CPU address |
|---|---|---|
| app start (CPU0 entry) | `0x011000` | `0x010000` |
| app1 start | `0x1DC000` | `0x1C0000` |
| app1 end | `0x253000` | `0x230000` |

An update package carries the CRC-free (CPU-view) image; the bootloader writes it
into the code partitions in the 34-byte block format.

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

- Flash chip vendor/JEDEC id; which other parts of the user-data partition are in
  use; byte order of the stored CRC-16 (all from a full flash read-back).
- Whether the persistent config and backup-UID survive every update path as
  assumed (confirm by reading identity back after an update).
