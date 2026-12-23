# Q-0004 - Application link and header requirements

- **Status:** answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-007, SPEC-010
- **Doc affected:** docs/hardware/11-soc-bk7256.md

## Question

Load address, entry and vector conventions, any header or metadata block the bootloader expects before the application image, and maximum application size.

Cross-reference: Prerequisite for the first boot test T1b.

## Answer

(2026-12-23)

- CPU0 application linked for CPU address 0x10000; first byte = reset entry
  (RISC-V startup), no header/metadata block in front; SoC name `BK7256` at image
  offset 0x100 and `head` at 0x110 as laid out by the SDK's standard startup.
- CPU1 image (optional) linked for 0x1C0000.
- Code partitions are stored as 34-byte blocks (32 data + CRC-16); CPU address =
  physical x 32/34 (app physical 0x011000 = CPU 0x10000).
- Max logical size: CPU0 0x1B0000 bytes, CPU1 0x70000 bytes; whole package
  <= 0x187000 bytes, raw <= 0x220000.
- Delivery: as RBL package (bootloader writes the CRC blocks) or wired as an SDK
  CRC-block image from physical 0x011000.

- Resulting spec change: SPEC-010-R004..R006, SPEC-007-R020/R021
- Resulting doc change: docs/hardware/11-soc-bk7256.md, 12-memory-and-flash.md
- Vector added/updated: none
