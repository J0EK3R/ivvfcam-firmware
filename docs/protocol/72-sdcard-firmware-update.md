# 72 - Firmware update via the SD card

The camera can flash a firmware image placed on the SD card. This is the most
reliable update path on the reference build.

## Location and filename

- The camera scans the directory **`upk/`** in the SD-card root (FatFs drive `1:`,
  path `1:/upk`).
- Any entry whose name **contains** `.bin` or `.Bin` is accepted (a plain
  substring match, case-sensitive for those two spellings; all-caps `.BIN` does
  **not** match). There is no filename prefix requirement.
- Recommended name: `upk/upd_pk0.bin` (lowercase `.bin`; `upd_pk0` matches the
  update-log slot convention).

## Trigger

The scan runs **whenever a card is mounted and ready** - at boot with a card
inserted, and after a hot-insert (remount). It is not behind a factory/test mode.
(Boot-trigger is confirmed from behaviour; hot-insert timing is `TBD-hardware`.)

## File format and checks (device side)

- The file must be the **packaged update image** (the same RBL container format
  served as the online download, AES-encrypted + compressed; see
  [81-ota-image-format.md](81-ota-image-format.md)) - **not** a decrypted raw
  image.
- The camera reads the first 128 bytes and validates a **4-byte package
  signature** (the packaged header's leading word): byte 2 must be `0x80`; all
  known packages start `20 20 80 0c`. A file that fails prints `Invalid pack file
  type <path>!` / `Unknow PackHead` and is rejected. A package that starts with a
  plain `RBL\0` magic fails this check.
- It then checks the file **fits** the update partition: at most `0x187000`
  (1601536) bytes (else `UPD Too Big <n>`).
- While writing, the camera restores bytes 0..3 of the staged copy to `RBL\0`.
- There is **no device-side version comparison** on this path and no app-side
  body-CRC check: after the signature/size gate the whole file is streamed to the
  update partition. The image's own header-CRC and body-CRC are validated by the
  bootloader on the next boot (see [81-ota-image-format.md](81-ota-image-format.md)).

So the same version or a custom build can be written; the only hard gates on this
path are the 4-byte signature, the size-fits check, and the bootloader's own
validation on reboot.

## De-duplication

The camera records flashed files in `upk/UpdateLog.txt` (slot keys `upd_pk0`,
`upd_pk1`, ...). A file already listed there is **skipped** (printed as "already
updated"). To re-flash the same file, delete `upk/UpdateLog.txt` first. The same
file on the same card is therefore flashed only once.

## What it writes + recovery

- The whole packaged image is written to the **update/download partition** only;
  the running application partition is **not** overwritten by the running app. The
  bootloader validates and applies the staged image on the next boot.
- Bootloader, per-device persistent entries (UID, P2P config, camera password,
  RF calibration, backup-UID area) are **not** touched by this path.
- **Recovery picture:** low brick risk. A corrupt/short/wrong image is rejected by
  the bootloader, which keeps the current application; the usual failure mode is
  "nothing happens / stays on the old firmware", not a dead device. There is no
  A/B application slot, so the realistic brick scenarios are power loss during the
  bootloader's in-place copy, or a validly-packaged but functionally broken
  application - both recoverable only over a wired path.

## Custom-image caveat (key handling)

A custom image must be packaged with the AES key the bootloader expects. Flashing
an unmodified stock package carries no key risk. Whether a self-packaged image
encrypted with the packager's default key actually boots is **not confirmed on
hardware** (`TBD-hardware`); see [81-ota-image-format.md](81-ota-image-format.md)
and `SPEC-007`.

## User procedure

1. Prepare the packaged image (stock image to re-flash the same version, or a
   correctly packaged custom build).
2. FAT32-format a card; create `upk/` in the root; copy the image as
   `upk/upd_pk0.bin`.
3. Ensure there is no stale `upk/UpdateLog.txt` on the card.
4. Insert the card and power on (hot-insert also works). The camera validates the
   header, writes the update partition, and reboots; the bootloader applies the
   image. `upk/UpdateLog.txt` is written so the next boot with the same card does
   not re-flash.
