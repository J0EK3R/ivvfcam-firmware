# SPEC-007 - Firmware update

Normative update behaviour: trigger paths, image format, validation and recovery.
Background: [../docs/protocol/80-firmware-update-online.md](../docs/protocol/80-firmware-update-online.md),
[../docs/protocol/81-ota-image-format.md](../docs/protocol/81-ota-image-format.md),
[../docs/protocol/72-sdcard-firmware-update.md](../docs/protocol/72-sdcard-firmware-update.md),
[../docs/protocol/82-chunked-session-push.md](../docs/protocol/82-chunked-session-push.md).

## 1. Image container (RBL)

- **SPEC-007-R001 (MUST).** An update image MUST be a 96-byte RBL header + body.
  The header MUST carry: algorithm `0x0102` (AES-256 + gzip), raw_size, pkg_size
  (= file size - 96), a header-CRC32 (standard reflected CRC-32, poly 0xedb88320,
  computed with magic `RBL\0`), a body-CRC32, and an FNV-1a-32 of the raw image.
- **SPEC-007-R002 (MUST).** The body MUST be gzip-compressed then AES-256-CBC
  encrypted (PKCS#7 padded to 16 bytes). The gzip trailer (CRC-32 + ISIZE) covers
  the decompressed image.
- **SPEC-007-R003 (MUST).** The shipped magic MAY be a non-`RBL` leading word
  (observed `20 20 80 0c`); the device MUST normalise it to `RBL\0` before checking,
  and MUST NOT reject a non-`RBL` leading word.
- **SPEC-007-R004 (MUST).** The body MUST be encrypted with the **fixed packager
  AES-256-CBC key/IV** below (the key/IV required for interoperability, so that an
  image packed by one implementation is accepted by another). The key and IV are
  the ASCII strings `0123456789ABCDEF0123456789ABCDEF` (32 bytes = AES-256) and
  `0123456789ABCDEF` (16 bytes):

  | field | bytes (hex) |
  |---|---|
  | Key (AES-256) | `30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46 30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46` |
  | IV | `30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46` |
  | Mode | AES-256-CBC, PKCS#7 padding |

  See the reproducible crypto test vector in [vectors/ota-image.md](vectors/ota-image.md).
  (A firmware that only *consumes* images must use the same key the bootloader
  expects; see R013.)

## 2. Device-side validation (apply)

- **SPEC-007-R005 (MUST).** On apply the device MUST, in order: recognise the
  package signature/header type (reject unknown), normalise the magic, verify the
  header-CRC32, check the image length and that it fits the update partition, verify
  the body-CRC32, then stage the body in the update/download partition and reboot.
- **SPEC-007-R006 (MUST NOT).** The device as reference does **not** perform a
  signature/public-key check, an FNV recomputation, or a model/version/downgrade
  check on apply. A hardened iVVFCam firmware **SHOULD** add an authenticity check
  (signature) - see R014.

## 3. Trigger paths

- **SPEC-007-R007 (MUST).** SD-card path: the device MUST scan `1:/upk` for a file
  whose name contains `.bin`/`.Bin`, validate the 4-byte package signature, check
  size-fits, stage the whole packaged image, append `upk/UpdateLog.txt`, and reboot.
  A file already listed in `UpdateLog.txt` MUST be skipped (flash-once). No version
  check applies on this path.
- **SPEC-007-R008 (MUST).** The SD scan MUST run whenever a card is mounted and
  ready (at boot with a card in; hot-insert timing is `TBD-hardware`), not behind a
  factory/test mode.
- **SPEC-007-R009 (MAY).** Online self-download: control class 0x1a sub 3 carries a
  0xcc-byte payload (`u8 opcode` [0x01 start / 0x00 status], 3 reserved, `char
  URL[0x98]` at offset 4, zero pad) telling the device to fetch an image over HTTP.
  On the reference build this is accepted but not acted upon; an iVVFCam firmware MAY
  implement it. Vector [vectors/ota-trigger-start.hex](vectors/ota-trigger-start.hex).
- **SPEC-007-R010 (MAY).** Chunked session push: a dedicated channel accepts
  messages `{u16 magic 0xda95, u16 sub, u32 body_len, body}` with sub 0xdaa5 start /
  0xa0dd data / 0xaadd end, staging to the same update partition.
- **SPEC-007-R011 (MUST).** The online update **check** (where used) MUST issue
  `GET /upk/queryUpgrade?...` / `GET /upk/download?...` with `Host:` set to the
  server IP and the `User-Agent` wire constant `iWFCam App` (see
  [../docs/protocol/80-firmware-update-online.md](../docs/protocol/80-firmware-update-online.md)).
  The `CurrVer` value is derived from the model-string version (vector
  [vectors/version-code.md](vectors/version-code.md)). The "only upgrade" version
  gate is enforced server-side, not on the device.

## 4. Recovery

- **SPEC-007-R012 (MUST).** All trigger paths MUST write only the update/download
  staging partition; the running application MUST remain intact until the bootloader
  applies a validated image on reboot. There is no A/B application slot; the
  bootloader, persistent config, backup-UID and RF-calibration regions MUST NOT be
  touched by an application-only update.

## 5. Open / decision items

- **SPEC-007-R013 (`TBD-hardware`).** Whether a self-packaged image encrypted with
  the packager default key boots is unconfirmed on hardware (flash a stock image
  first; no key risk).
- **SPEC-007-R014 (SHOULD, forward-looking).** A clean-room iVVFCam firmware SHOULD
  verify an image's authenticity (e.g. a signature) on apply, going beyond the
  original's CRC-only check, to prevent an attacker on the LAN from flashing
  arbitrary firmware via the SD or push paths.
