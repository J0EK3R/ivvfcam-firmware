# Q-0006 - RBL header byte-offset table and header-CRC input

- **Status:** answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-007-R001, R003
- **Doc affected:** docs/protocol/81-ota-image-format.md

## Question

The 96-byte header lists its fields but no byte-offset and endianness table exists (magic, algorithm, timestamp, name, version, serial, raw_size, pkg_size, CRCs, hash). Also: is the CRC field zeroed when the header CRC is computed? A golden header vector for a toy payload is needed.

Cross-reference: Needed for stage 0 (packer/verifier).

## Answer

(2026-12-23)

- Full offset table (little-endian): magic 0x00/4, algo 0x04/2, algo2 0x06/2,
  timestamp 0x08/4, name 0x0c/16, version 0x1c/24, sn 0x34/24, body_crc32 0x4c,
  hash 0x50, raw_size 0x54, pkg_size 0x58, hdr_crc32 0x5c.
- Header CRC-32 input = bytes 0x00..0x5b (92 bytes) with bytes 0..3 set to
  `RBL\0`; the CRC field is outside the input (not zeroed, just excluded).
- gzip header `1f 8b 08 00 00 00 00 00 04 00`, deflate level 6.
- Golden vectors: reference-package field values (header CRC 0xfeaf96c4 matches
  only with `RBL\0`) and a complete 192-byte toy package in both leading-word forms.

- Resulting spec change: SPEC-007 section 1a (R015-R021)
- Resulting doc change: docs/protocol/81-ota-image-format.md
- Vector added/updated: specs/vectors/rbl-header.md
