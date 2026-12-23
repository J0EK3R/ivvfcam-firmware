# Q-0003 - Flash chip and complete partition table

- **Status:** partially-answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-010, SPEC-007-R012
- **Doc affected:** docs/hardware/12-memory-and-flash.md

## Question

Flash size, vendor/ID and sector size, plus offsets and sizes of bootloader, application, staging, key/value area, backup UID and RF calibration. Our link and partition setup must match the stock layout.

Cross-reference: Obtained together with the read-back in T2.

## Answer

(2026-12-23)

Partition table answered; flash vendor/JEDEC id `needs-hardware`.

- 4 MiB flash. bootloader 0x000000/0x11000, app 0x011000/0x1CB000, app1
  0x1DC000/0x77000, download 0x253000/0x187000, user data 0x3DA000/0x24000
  (key/value env 0x3EB000/0x2000, backup identity sector 0x3E9000), RF calibration
  0x3FE000/0x1000, network info 0x3FF000/0x1000 (physical start/size).
- Identical to the public SDK default 4 MiB `bk7256` table.
- Erase granularity 4 KiB (all regions 4 KiB aligned).
- Open: chip vendor/JEDEC id (printed on the UART at start-up), CRC-16 byte order.

- Resulting spec change: SPEC-010 section 1 (R001-R003)
- Resulting doc change: docs/hardware/12-memory-and-flash.md
- Vector added/updated: none
