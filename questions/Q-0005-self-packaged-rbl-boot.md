# Q-0005 - Does a self-packaged RBL boot?

- **Status:** needs-hardware
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-007-R013
- **Doc affected:** docs/protocol/99-open-points.md

## Question

Does an RBL packed with the documented packager key and our own name/version boot via the SD path and via the wired-staged path? Which header field values does the bootloader require (name, version ordering, serial)? This is the go/no-go item for the SD/OTA route.

Cross-reference: Tests T1a (stock re-flash) and T1b (marked custom build) in docs/hardware/21-hardware-test-plan.md.

## Answer

(2026-12-23)

Everything that can be known without hardware is in the spec; the boot itself
stays the T1b go/no-go.

- App-side gates of the reference firmware (SD path): leading word byte 2 =
  0x80 (use `20 20 80 0c`), file <= 0x187000 bytes, not yet in `UpdateLog.txt`.
  A plain `RBL\0` package is rejected by this gate.
- The staged copy gets `RBL\0` restored; the bootloader then validates header
  CRC, body CRC, decrypts with the default key and inflates.
- All header fields of reference packages equal the public SDK packager defaults
  (name `app`, version `2`, sn `00010203040506070809`), so a self-packaged image
  per SPEC-007 section 1a differs only in timestamp, payload and derived fields.
  Keep name/version/sn identical (SPEC-007-R019).
- The bootloader is not contained in any update package; whether it compares
  version/name is unknown -> T1a (stock re-flash) then T1b.

- Resulting spec change: SPEC-007-R013, R017, R019
- Resulting doc change: docs/protocol/72-sdcard-firmware-update.md, 81-ota-image-format.md
- Vector added/updated: specs/vectors/rbl-header.md
