# Vector - RBL update package header and a complete toy package (SPEC-007)

Byte-level vectors for the 96-byte RBL header defined in
[../SPEC-007-update.md](../SPEC-007-update.md) section 1a. All integers are
**little-endian**; byte offsets count from the first byte of the file (offset 0).
Hex dumps list 16 bytes per line, lowest offset first.

Algorithms used (independently re-implemented to produce the values below):

- CRC-32 = standard reflected CRC-32 (zlib / IEEE 802.3: poly `0xedb88320`,
  init `0xffffffff`, final XOR `0xffffffff`).
- FNV-1a-32 = offset basis `0x811c9dc5`, prime `0x01000193`, for each byte
  `h = (h XOR byte) * prime mod 2^32`.
- AES-256-CBC with the fixed packager key/IV from [ota-image.md](ota-image.md),
  PKCS#7 padding.

## 1. Header field values of the reference firmware package (1.5.12)

The reference package `BK56-W2C-1-5-12.bin` (size 924320 bytes, SHA-256 in
[../../docs/hardware/firmware-versions.md](../../docs/hardware/firmware-versions.md))
carries this header. It lets a verifier be checked against a real package: run the
verifier on that file and compare every field.

| off | size | field | value (hex bytes as stored) | decoded |
|---|---|---|---|---|
| 0x00 | 4 | leading word | `20 20 80 0c` | shipped package signature (canonical magic would be `52 42 4c 00` = `RBL\0`) |
| 0x04 | 2 | algo | `02 01` | `0x0102` = AES-256 + gzip |
| 0x06 | 2 | algo2 | `00 00` | 0 |
| 0x08 | 4 | timestamp | `94 98 c9 66` | `0x66c99894` = 1724487828 = 2024-08-24 08:23:48 UTC |
| 0x0c | 16 | name | `61 70 70 00` + 12 x `00` | `app` |
| 0x1c | 24 | version | `32 00` + 22 x `00` | `2` |
| 0x34 | 24 | sn | ASCII `00010203040506070809` + 4 x `00` | `00010203040506070809` |
| 0x4c | 4 | body_crc32 | `bb e7 23 c5` | `0xc523e7bb` = CRC-32 of file bytes 96..end |
| 0x50 | 4 | hash | `74 f6 70 6b` | `0x6b70f674` = FNV-1a-32 of the 1870208-byte raw image |
| 0x54 | 4 | raw_size | `80 89 1c 00` | 1870208 |
| 0x58 | 4 | pkg_size | `40 1a 0e 00` | 924224 = 924320 - 96 |
| 0x5c | 4 | hdr_crc32 | `c4 96 af fe` | `0xfeaf96c4` |

Header CRC check for this package:

| input to CRC-32 (bytes 0x00..0x5b, 92 bytes) | result |
|---|---|
| with the leading word replaced by `RBL\0` | `0xfeaf96c4` = stored value (match) |
| with the leading word as shipped (`20 20 80 0c`) | `0x4bae04d8` (no match) |

Body facts of the same package (after AES-256-CBC decryption with the packager
key/IV): gzip stream length 924218 bytes, PKCS#7 pad length 6, gzip member header
`1f 8b 08 00 00 00 00 00 04 00`, deflate data identical to zlib level 6
(window 15, memory level 8, default strategy) of the raw image. Re-packing the
decrypted raw image with the pipeline in SPEC-007 therefore reproduces the
reference package **byte for byte** (same SHA-256) when the reference timestamp is
reused.

## 2. Complete toy package (golden vector for packer and verifier)

Input raw image (64 bytes): `00 01 02 ... 3e 3f` (byte value = its offset).

| quantity | value |
|---|---|
| raw_size | 64 |
| FNV-1a-32 of raw | `0x6d3a0905` |
| CRC-32 of raw (in the gzip trailer) | `0x100ece8c` |
| gzip stream length | 84 bytes |
| PKCS#7 pad | 12 bytes of `0c` |
| body length = pkg_size | 96 |
| body_crc32 | `0x0108c1b3` |
| timestamp | 1767225600 = 2026-01-01 00:00:00 UTC |
| name / version / sn | `app` / `2` / `00010203040506070809` |
| hdr_crc32 (over bytes 0..91 with `RBL\0`) | `0x5519f03a` |
| total file size | 192 bytes |

gzip stream (84 bytes, before padding):

```
1f 8b 08 00 00 00 00 00 04 00 63 60 64 62 66 61
65 63 e7 e0 e4 e2 e6 e1 e5 e3 17 10 14 12 16 11
15 13 97 90 94 92 96 91 95 93 57 50 54 52 56 51
55 53 d7 d0 d4 d2 d6 d1 d5 d3 37 30 34 32 36 31
35 33 b7 b0 b4 b2 b6 b1 b5 b3 07 00 8c ce 0e 10
40 00 00 00
```

Header, canonical form (offsets 0x00..0x5f):

```
52 42 4c 00 02 01 00 00 00 b9 55 69 61 70 70 00
00 00 00 00 00 00 00 00 00 00 00 00 32 00 00 00
00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
00 00 00 00 30 30 30 31 30 32 30 33 30 34 30 35
30 36 30 37 30 38 30 39 00 00 00 00 b3 c1 08 01
05 09 3a 6d 40 00 00 00 60 00 00 00 3a f0 19 55
```

Body (offsets 0x60..0xbf, AES-256-CBC of gzip stream + padding):

```
99 d1 c9 5a a8 ab 5c e9 26 c4 2a 9f 81 c8 99 96
99 7d 4f f6 5b 13 66 15 7e 8a f6 f4 31 a0 13 86
15 77 71 51 e0 6d 85 28 4b de 57 d4 8f 45 4a a4
d7 be e2 7f b5 33 9e c6 52 83 27 82 2d 6e 33 9c
6e 90 3e 3e 3f 85 fd 88 ab 87 3b cc 4b c2 ab 74
dd fd d9 03 40 0a 89 5b 77 83 1d 9a 33 dc 77 77
```

Shipped form = canonical form with bytes 0x00..0x03 replaced by `20 20 80 0c`
(nothing else changes; the stored hdr_crc32 stays `0x5519f03a`).

| form | SHA-256 of the 192-byte file |
|---|---|
| canonical (`RBL\0`) | `7487e935f8d08144ff0e980da815833418b93c6939e066a87238bdfa77a620c6` |
| shipped (`20 20 80 0c`) | `805912d32706a2c78b3913a17fd8b895fa095bfb835971c0a44f6f34f893ae96` |

Required verifier results for the toy package (both forms): header CRC over
`RBL\0` matches; body CRC matches; pkg_size = file size - 96; decrypt + strip
padding + gunzip returns exactly the 64-byte raw image; FNV-1a-32 of the result
equals the hash field.

Negative checks a verifier must report: shipped form with the header CRC computed
over the leading word as stored (mismatch); any flipped body byte (body CRC
mismatch); pkg_size not equal to file size - 96.
