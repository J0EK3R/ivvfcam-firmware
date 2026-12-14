# Vector - IR-LED weekly schedule (control class 0x13)

The schedule is three u32 words (`SCH_0`, `SCH_1`, `SCH_2`) forming a 96-bit mask
of 15-minute slots, LSB-first within each word, `SCH_0` holding the lowest slots.
Bit `i` set = IR-LED ON during the slot starting at minute `i*15`. The ON window is
`[on, off)` modulo 24 h (wraps past midnight when `on > off`).

```
bit i (0..95) -> word SCH_[i/32], bit (i%32); slot start minute = i*15
encode: for i in 0..95: m=i*15
          if on>off: set i if (m<off) or (m>=on)
          else:      set i if (on<=m<off)
```

## Example (observed on a device)

Bytes: `mode = 2`, `SCH_0 = 0x001FFFFF`, `SCH_1 = 0x00000000`,
`SCH_2 = 0xFFFFE000`.

Decoded (recomputed independently):

- `SCH_0 = 0x001FFFFF` -> bits 0..20 set -> slots 0..20 ON -> 00:00..05:15
- `SCH_1 = 0` -> slots 32..63 OFF
- `SCH_2 = 0xFFFFE000` -> bits 13..31 set -> slots 77..95 ON -> 19:15..24:00
- Merged (wraps midnight): **IR-LED ON 19:15 -> OFF 05:15**

On the wire the three words sit at data offsets 0x18 / 0x1c / 0x20 within the
40-byte class-0x13 payload, with `mode` at 0x14. `mode = 0` + all-zero words means
"schedule not set".
