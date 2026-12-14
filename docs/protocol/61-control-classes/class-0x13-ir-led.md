# Control class 0x13 - IR-LED weekly schedule (and IR-cut state)

The night-vision IR-LED illuminator has its own on/off **weekly schedule**,
carried by control class 0x13. This is **separate** from the SD-card record
schedule (class 0x0f, 0x1c..0x6f block). Framing is the generic control command
(type 1, see [../60-control-commands.md](../60-control-commands.md)). Byte order
little-endian. "Data offset" = payload byte (record offset 0x1c + the value).

## Command and reply

- The client sets the IR-LED config with class 0x13 **sub 2**, n = 40 (0x28).
- The camera reports (and unsolicited-pushes) the current IR-LED state as class
  0x13 **sub 1**, same 40-byte struct.

## 40-byte IR-LED config struct (schedule fields)

| data off | size | type | field | meaning |
|---|---|---|---|---|
| 0x14 | 4 | u32 | mode/enable | 0 = schedule not set, 2 = schedule active |
| 0x18 | 4 | u32 | SCH_0 | 15-minute slots 0..31 of the day |
| 0x1c | 4 | u32 | SCH_1 | 15-minute slots 32..63 of the day |
| 0x20 | 4 | u32 | SCH_2 | 15-minute slots 64..95 of the day |

The other fields of the 40-byte struct are status/capability words (IR disabled
flag, IR-LED opened, IR-cut opened, caps/version) and are not part of the
schedule.

## Bit layout

The day is split into **96 slots of 15 minutes** (slot `i` starts at minute
`i*15`). The three words form a 96-bit mask, **LSB-first within each word**, with
`SCH_0` holding the lowest slots:

```
bit index  i (0..95)  ->  word = SCH_[i / 32] , bit = (i % 32)
slot start minute m   =  i * 15
bit set               =  IR-LED forced ON during that 15-minute slot
```

Building the mask from an on/off time (minutes of day `on`, `off`):

```
for i in 0..95:
    m = i * 15
    if on > off:          # window wraps past midnight (typical night vision)
        set bit i if (m < off) or (m >= on)
    else:                 # same-day window
        set bit i if (on <= m < off)
```

So the ON window is `[on, off)` modulo 24 h.

## Reproducible example (observed 2026-12-09)

A camera with an IR-LED schedule set reported:
`mode = 2`, `SCH_0 = 0x001FFFFF`, `SCH_1 = 0x00000000`, `SCH_2 = 0xFFFFE000`.

Decoding (verified by an independent re-implementation, see
[../../../specs/vectors/ir-led-schedule.md](../../../specs/vectors/ir-led-schedule.md)):

- `SCH_0 = 0x001FFFFF` = bits 0..20 set = slots 0..20 ON = 00:00..05:15
- `SCH_1 = 0` = slots 32..63 OFF
- `SCH_2 = 0xFFFFE000` = bits 13..31 set = slots 77..95 ON = 19:15..24:00
- Merged (wraps midnight): **IR-LED ON 19:15 -> OFF 05:15**.

A camera with no schedule reported `mode = 0` and all three words 0.

## IR-cut

The camera tracks the mechanical IR-cut filter state alongside the IR-LED (the
IR-cut opened flag in the struct); it follows the night-mode/IR-LED state. The
hardware wiring is described in [../../hardware/10-board.md](../../hardware/10-board.md).
