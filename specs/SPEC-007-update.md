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
  Byte offsets: section 1a. This is the RT-Thread-style RBL format as produced by
  the public Beken Armino SDK OTA packager with its default settings; the only
  difference of shipped reference packages is the leading word (R017).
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

## 1a. Header byte layout (normative)

All multi-byte integers are **little-endian**. Offsets count from the first byte of
the package file (offset 0). Text fields are ASCII, NUL-padded to the field size.
Golden vectors: [vectors/rbl-header.md](vectors/rbl-header.md) (reference-package
field values + a complete toy package).

| off | size | field | content |
|---|---|---|---|
| 0x00 | 4 | leading word | canonical magic `52 42 4c 00` (`RBL\0`); shipped packages carry `20 20 80 0c` (R003, R017) |
| 0x04 | 2 | algo | `0x0102` (stored `02 01`): low byte 0x02 = AES-256-CBC, high byte 0x01 = gzip |
| 0x06 | 2 | algo2 | 0 |
| 0x08 | 4 | timestamp | packaging time, Unix seconds (UTC) |
| 0x0c | 16 | name | target partition name, `app` |
| 0x1c | 24 | version | version text; reference packages carry `2` |
| 0x34 | 24 | sn | ASCII `00010203040506070809` (20 characters + 4 NUL) |
| 0x4c | 4 | body_crc32 | CRC-32 of the body (file bytes 0x60..end) |
| 0x50 | 4 | hash | FNV-1a-32 of the raw (decompressed) image |
| 0x54 | 4 | raw_size | length of the raw image in bytes |
| 0x58 | 4 | pkg_size | length of the body in bytes (= file size - 96) |
| 0x5c | 4 | hdr_crc32 | CRC-32 over bytes 0x00..0x5b (92 bytes) **with bytes 0x00..0x03 = `RBL\0`** |
| 0x60 | pkg_size | body | AES-256-CBC(PKCS#7(gzip(raw))) |

- **SPEC-007-R015 (MUST).** A packer MUST write the fields at exactly the offsets
  above. The header CRC-32 MUST be computed over bytes 0x00..0x5b with the canonical
  magic `RBL\0` in bytes 0x00..0x03, regardless of the leading word that is finally
  stored. The hdr_crc32 field itself (0x5c..0x5f) is not part of the CRC input (it
  is not zeroed; it is simply outside the 92-byte range).
- **SPEC-007-R016 (MUST).** CRC-32 is the standard reflected CRC-32 (poly
  `0xedb88320`, init `0xffffffff`, final XOR `0xffffffff`); the hash is FNV-1a-32
  (basis `0x811c9dc5`, prime `0x01000193`) over the raw image.
- **SPEC-007-R017 (MUST).** A package intended for the **SD-card path of the
  reference firmware** MUST start with the leading word `20 20 80 0c`. The
  reference firmware's SD gate reads the first bytes of the file and rejects it
  ("unknown pack head") unless byte 2 equals `0x80`; a package that starts with the
  canonical `RBL\0` (byte 2 = `0x4c`) is therefore **rejected** on that path. When
  writing the package to the update partition the reference firmware restores
  bytes 0..3 to `RBL\0` (if bytes 4..7 are not already `RBL\0`), so the staged
  copy the bootloader reads is a canonical RBL. A packer SHOULD use exactly
  `20 20 80 0c` (the value of all known packages) rather than another word with
  byte 2 = `0x80`.
- **SPEC-007-R018 (MUST).** The gzip member MUST start with the fixed 10-byte header
  `1f 8b 08 00 00 00 00 00 04 00` (deflate, no flags, mtime 0, XFL 4, OS 0),
  followed by the raw deflate stream and the standard trailer (CRC-32 of raw, then
  raw length mod 2^32, both little-endian). For byte-identical reproduction of
  reference packages the deflate stream is zlib level 6, window 15, memory level 8,
  default strategy. A verifier MUST NOT rely on byte-identical deflate output; it
  MUST decrypt, inflate and compare raw image, sizes, CRCs and hash.
- **SPEC-007-R019 (MUST).** name MUST be `app`; sn SHOULD be the ASCII text
  `00010203040506070809`; version SHOULD be `2` (the values of all known reference
  packages; the bootloader's use of name/version/sn is not confirmed, so deviating
  values are a needless risk - see R013).
- **SPEC-007-R020 (MUST).** Raw image layout inside the package: the raw image is
  the **logical** (CRC-free) application image as the CPU sees it. Raw offset 0 =
  CPU address `0x10000` (start of the CPU0 application). A package MAY also carry
  the CPU1 image: it then starts at raw offset `0x1B0000` (CPU address `0x1C0000`),
  the gap being zero-filled. Reference packages carry both (raw_size 1870208 =
  CPU0 image padded to `0x1B0000` + 100736 bytes CPU1 image). raw_size MUST NOT
  exceed `0x220000` (2228224) bytes; a CPU0-only image MUST NOT exceed `0x1B0000`
  (1769472) bytes. See [SPEC-010](SPEC-010-platform-requirements.md) section 2.
- **SPEC-007-R021 (MUST).** The whole package file (header + body) MUST NOT exceed
  the update/download partition size `0x187000` (1601536) bytes; the reference
  firmware rejects larger files ("too big") before writing.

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
  whose name contains `.bin`/`.Bin`, validate the 4-byte package signature (R017:
  byte 2 = `0x80`), check size-fits (R021), stage the whole packaged image, append
  `upk/UpdateLog.txt`, and reboot. A file already listed in `UpdateLog.txt` MUST be
  skipped (flash-once). No version check applies on this path. The reference
  firmware reads the file in 4 KiB chunks and restores the canonical `RBL\0` magic
  in the staged copy (R017). Names: any long file name containing the lowercase
  substring `.bin` (or `.Bin`); the all-caps 8.3 form `.BIN` does not match;
  recommended `upk/upd_pk0.bin`.
- **SPEC-007-R008 (MUST).** The SD scan MUST run whenever a card is mounted and
  ready (at boot with a card in, and after a remount), not behind a factory/test
  mode. The reference firmware runs it from its SD-card task a few seconds after
  boot (about 4 s warm-up); exact hot-insert latency is `TBD-hardware`.
- **SPEC-007-R022 (informative).** Console log lines the reference firmware prints
  on the SD path, useful as test oracles on the UART: `Try SDCard Update File
  <path> <n>`, `Start Update ...`, `ota write to 0x<addr>`, `Upgrade OK ! Reboot !`,
  ` -- Update pack OK`, `### Update All OK ###`; on failure `Invalid pack file type
  <path>!`, `Unknow PackHead`, `UPD Too Big <n>`, `Upgrade Error`,
  `Update pack Error`; skipped file `File <path> is Updated!`.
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
  first; no key risk). Supporting facts: the reference package decrypts with the
  default key, and every header field equals the public SDK packager default
  output (name `app`, version `2`, sn `00010203040506070809`, gzip header, level 6),
  so a package produced per section 1a differs from a reference package only in
  timestamp, raw image and the derived CRC/size/hash fields. The bootloader itself
  is not part of any update package, so its exact checks are known only from
  behaviour (staged-image validation per section 2).
- **SPEC-007-R014 (SHOULD, forward-looking).** A clean-room iVVFCam firmware SHOULD
  verify an image's authenticity (e.g. a signature) on apply, going beyond the
  original's CRC-only check, to prevent an attacker on the LAN from flashing
  arbitrary firmware via the SD or push paths.
