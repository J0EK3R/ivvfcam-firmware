# Q-0002 - Wired flash/recovery entry and full flash read-back

- **Status:** partially-answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-007-R013
- **Doc affected:** docs/hardware/17-debug-and-flashing.md

## Question

How does the SoC enter its serial loader (button, pad short, reset timing)? Which public host tool and command protocol applies, and how is the full flash read back before the first write?

Cross-reference: Test T2 (boot-mode pads) in docs/hardware/21-hardware-test-plan.md.

## Answer

(2026-12-23)

SoC/tool level answered; entry timing on this board `needs-hardware`.

- The wired route is the Beken serial download protocol on UART1 (same pins as
  the console): the host tool repeats its link-check request while the camera is
  reset or power-cycled, the bootloader answers shortly after reset and accepts
  read/erase/write at a raised baud rate. No boot strap pin is needed.
- Full read-back: read physical 0x000000..0x3FFFFF (4 MiB) with the same tool
  before any write; keep it private.
- Writes for own images start at physical 0x011000 (never the bootloader).
- Open: presence/timing of the download handler in this camera's bootloader, pad
  access (T2).

- Resulting spec change: SPEC-010-R002, R006
- Resulting doc change: docs/hardware/17-debug-and-flashing.md
- Vector added/updated: none
