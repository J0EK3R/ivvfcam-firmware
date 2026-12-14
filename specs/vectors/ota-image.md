# Vector - OTA image crypto (SPEC-007)

The RBL update-image body is **gzip-compressed, then AES-256-CBC encrypted**
(PKCS#7 padded to 16 bytes), under a **fixed packager key/IV** that an
interoperable implementation must use to pack or unpack images. The key and IV are
the ASCII strings below (so the 32-character key = 32 bytes = AES-256, the
16-character IV = 16 bytes).

## Key and IV (fixed packager key)

| field | ASCII | bytes (hex) |
|---|---|---|
| Key (AES-256) | `0123456789ABCDEF0123456789ABCDEF` | `30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46 30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46` |
| IV | `0123456789ABCDEF` | `30 31 32 33 34 35 36 37 38 39 41 42 43 44 45 46` |
| Mode | AES-256-CBC, PKCS#7 padding | - |

## Packaging pipeline (raw image -> packaged RBL)

1. `gzip` the raw application image (deflate; the gzip trailer carries CRC-32 +
   ISIZE over the raw image).
2. PKCS#7-pad the gzip stream to a multiple of 16 bytes.
3. AES-256-CBC encrypt with the key/IV above -> the body.
4. Prepend the 96-byte RBL header with algorithm `0x0102`, `raw_size`,
   `pkg_size` (= body length), the header-CRC32 (reflected CRC-32, poly
   `0xedb88320`, computed with magic `RBL\0`), the body-CRC32, and the FNV-1a-32 of
   the raw image. The shipped leading word is overwritten (observed `20 20 80 0c`);
   the device normalises it back to `RBL\0`.

Unpacking reverses steps 1-3 (AES-CBC decrypt, strip PKCS#7, gunzip).

## Reproducible crypto test vector

A single-block AES-256-CBC test (no gzip, no padding) to confirm an
implementation's AES matches, using the key/IV above:

| field | value |
|---|---|
| plaintext (16 bytes, ASCII) | `iVVFCam OTA test` = `69 56 56 46 43 61 6d 20 4f 54 41 20 74 65 73 74` |
| ciphertext (16 bytes, hex) | `b0 83 83 f9 ad 05 8b 46 9a 75 34 0a 13 66 e4 89` |

Reproduce (any AES-256-CBC implementation), e.g.:

```
printf 'iVVFCam OTA test' | \
  openssl enc -aes-256-cbc -nopad \
    -K 3031323334353637383941424344454630313233343536373839414243444546 \
    -iv 30313233343536373839414243444546 | xxd -p
# -> b08383f9ad058b469a75340a1366e489
```

A full packaged-image golden vector is not included because it would embed a
vendor firmware body; the key/IV table and this block test are sufficient to
validate the crypto path, and the header CRC-32 / body CRC-32 / FNV fields are
computable per the pipeline above.
