# Q-0001 - UART pads, voltage, baud rate and boot log

- **Status:** partially-answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-010 (platform), SPEC-007-R013
- **Doc affected:** docs/hardware/17-debug-and-flashing.md

## Question

Which board pads carry UART TX, RX and GND, at what voltage, with which baud rate and framing? What does the boot log look like at a normal boot? Needed to get any console and wired recovery for stage 1.

Cross-reference: Test T2 in docs/hardware/21-hardware-test-plan.md.

## Answer

(2026-12-23)

SoC level answered, board pads still `needs-hardware`.

- Console = SoC UART1: GPIO11 TX (camera output), GPIO10 RX, 3.3 V logic,
  115200 baud 8N1, no flow control (SDK default for `bk7256`).
- Expected early log lines: `ARMINO Version: v1.5.0`, `armino rev: ...`,
  `armino soc id: ...`, flash `id=0x...`.
- Open: which test pads carry GPIO10/GPIO11/GND on this board (T2).

- Resulting spec change: SPEC-010-R007 (section 3)
- Resulting doc change: docs/hardware/17-debug-and-flashing.md "Console and serial download"
- Vector added/updated: none
