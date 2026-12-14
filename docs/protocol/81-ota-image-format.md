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

### Header (96 bytes) - fields used for validation

| field | meaning |
|---|---|
| magic (first 4 bytes) | normally the ASCII `RBL\0`; the shipped package carries the leading word `20 20 80 0c` instead (the magic is deliberately overwritten by the packager) |
| algorithm | `0x0102` = AES-256 + gzip |
| timestamp | packaging time |
| name | image name (e.g. `app`) |
| version | image version counter |
| serial | packaging serial bytes |
| raw_size | size of the decompressed raw image |
| pkg_size | size of the body (= file size - 96) |
| header-CRC32 | CRC-32 over the header **computed with magic `RBL\0`** |
| body-CRC32 | CRC-32 over the body |
| hash | an FNV-1a-32 of the decompressed raw image |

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
raw CRC values for the vendor image are not reproduced here (they are specific to
that copyrighted image).
