# Q-0006 - RBL header byte-offset table and header-CRC input

- **Status:** open
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-007-R001, R003
- **Doc affected:** docs/protocol/81-ota-image-format.md

## Question

The 96-byte header lists its fields but no byte-offset and endianness table exists (magic, algorithm, timestamp, name, version, serial, raw_size, pkg_size, CRCs, hash). Also: is the CRC field zeroed when the header CRC is computed? A golden header vector for a toy payload is needed.

Cross-reference: Needed for stage 0 (packer/verifier).

## Answer

(Filled in by the dirty room.)
