# 81 - Update image format (RBL container) and validation

The firmware update image is an **RBL** container (an RT-Thread-style bootloader
image): a 96-byte header followed by an encrypted, compressed body. Byte order
little-endian.

## Container layout

```
+----------------------------+  offset 0
| 96-byte RBL header         |
+----------------------------+  offset 96
| body: AES-encrypted,       |
|   gzip-compressed image    |
+----------------------------+  end
```

### Header (96 bytes)

Little-endian; offsets from the first byte of the file. Text fields NUL-padded.

| off | size | field | meaning |
|---|---|---|---|
| 0x00 | 4 | magic / leading word | canonical ASCII `RBL\0`; the shipped package carries `20 20 80 0c` instead (see below) |
| 0x04 | 2 | algorithm | `0x0102` = AES-256 + gzip |
| 0x06 | 2 | algorithm 2 | 0 |
| 0x08 | 4 | timestamp | packaging time (Unix seconds, UTC) |
| 0x0c | 16 | name | image name, `app` |
| 0x1c | 24 | version | version text (reference: `2`) |
| 0x34 | 24 | serial | ASCII `00010203040506070809` |
| 0x4c | 4 | body-CRC32 | CRC-32 over the body (bytes 0x60..end) |
| 0x50 | 4 | hash | FNV-1a-32 of the decompressed raw image |
| 0x54 | 4 | raw_size | size of the decompressed raw image |
| 0x58 | 4 | pkg_size | size of the body (= file size - 96) |
| 0x5c | 4 | header-CRC32 | CRC-32 over bytes 0x00..0x5b **computed with magic `RBL\0`** |

Normative version and golden vectors:
[../../specs/SPEC-007-update.md](../../specs/SPEC-007-update.md) section 1a and
[../../specs/vectors/rbl-header.md](../../specs/vectors/rbl-header.md). The format
is the one the public Armino SDK OTA packager writes with its defaults; shipped
packages differ only in the leading word.

The leading word `20 20 80 0c` is a package signature checked by the camera on the
SD-card path (byte 2 must be `0x80`); when the camera writes the package to its
update partition it puts `RBL\0` back into bytes 0..3, so the bootloader sees a
canonical RBL. A package with a plain `RBL\0` magic is therefore rejected on the
SD-card path of the reference firmware.

### Raw image inside the package

The raw image is the CPU-view (CRC-free) application image: raw offset 0 = CPU
address `0x10000` (CPU0 application). The reference package also carries the CPU1
application at raw offset `0x1B0000` (CPU address `0x1C0000`), the gap zero-filled.
Limits: raw_size <= `0x220000`, package file <= `0x187000` bytes (update partition
size). See [../hardware/12-memory-and-flash.md](../hardware/12-memory-and-flash.md).

The CRC-32 is the standard reflected CRC-32 (polynomial `0xedb88320`). The
header-CRC32 is computed over the header with the magic set to `RBL\0`, which is
why genuine packages ship the magic overwritten (`20 20 80 0c`): the device
normalises the magic back to `RBL\0` before checking.

### Body

- The body is **gzip-compressed** then **AES-256-CBC encrypted** (PKCS#7 padded to
  the 16-byte block). The gzip trailer (CRC-32 + ISIZE) inherently covers the
  decompressed raw image, so a corrupt plaintext is caught at decompression time.
- **AES key/IV:** the body is encrypted with a **fixed packager key/IV** that an
  interoperable implementation must use. The key and IV are the ASCII strings
  `0123456789ABCDEF0123456789ABCDEF` (32 bytes = AES-256) and `0123456789ABCDEF`
  (16 bytes):

  | field | bytes (hex) |
  |---|---|
  | Key (AES-256) | `30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46 30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46` |
  | IV | `30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46` |

  Mode is AES-256-CBC. See
  [../../specs/SPEC-007-update.md](../../specs/SPEC-007-update.md) and the test
  vector [../../specs/vectors/ota-image.md](../../specs/vectors/ota-image.md).

## Device-side validation (apply)

The device validates an update image in roughly this order:

1. Recognise the 4-byte package signature / header type (reject unknown types).
2. Normalise the magic to `RBL\0` if it is not already (a non-`RBL` leading word
   is **not** rejected - it is rewritten).
3. Verify the **header-CRC32** (over `RBL\0`).
4. Check the image **length** and that it **fits** the update partition.
5. Verify the **body-CRC32**.
6. Write the body to the update/download partition; set the update flag; reboot.
7. On the next boot the bootloader AES-decrypts + decompresses the staged image
   into the application partition.

What the device does **not** check on apply:

- **No signature / public-key verification.**
- **No FNV recomputation** (the hash field is not re-verified on the device).
- **No model / version / downgrade check on the device** - the "only upgrade" rule
  is enforced server-side (see [80-firmware-update-online.md](80-firmware-update-online.md)),
  not by the camera. A same-version or lower-version valid RBL is accepted.

## Recovery / brick picture

- The image is staged in the update/download partition first; the running
  application is overwritten only by the bootloader on reboot, after validation. A
  bad/short/wrong-CRC image aborts before the application is touched -> the old
  firmware keeps running.
- There is **no A/B application slot**. Realistic brick scenarios: power loss
  during the bootloader's in-place copy/decompress, or a CRC-valid but functionally
  broken application. Both are recoverable only over a wired path, not over the
  update channel. The per-device entries (UID, P2P config, camera password, RF
  calibration, backup-UID area) and the bootloader are not touched by an
  application-only update.

## Reproducibility

The reference version's size and SHA-256 are listed in
[../hardware/firmware-versions.md](../hardware/firmware-versions.md). The header
CRC-32 / body CRC-32 / FNV are computable from an image with the algorithm above;
the reference package's header field values (including its CRCs) are listed in
[../../specs/vectors/rbl-header.md](../../specs/vectors/rbl-header.md) so a
verifier can be checked against the real package.
