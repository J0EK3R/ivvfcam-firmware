# Vector - password field (SPEC-003)

The 16-byte connect password field (`1TEG` 0x000d, offset 0x20) may be plain
(NUL-padded) or hashed. Hashed form:
`"\t" + hex(((RSHash(pwd) & 0xFFFF) << 32) | JSHash(pwd))`, NUL-padded to 16
bytes; the empty password hashes to `\t0`.

```
RSHash:  a = 0xF8C9 ; h = 0
         for each byte c of pwd: h = (h*a + c) mod 2^32 ; a = (a*0x5C6B7) mod 2^32
JSHash:  h = 0x4E67C6A7
         for each byte c of pwd: h = h XOR ((h<<5) + c + (h>>2))   (32-bit)
```

The 48-bit value is printed as lowercase hex with no leading zeros, prefixed by a
tab (0x09).

## Values

The three non-empty rows were recomputed independently from the formula above. The
**empty password is a device special case**: the device sends `\t0`, which is **not**
the formula output - the formula for an empty input would give `\t4e67c6a7`
(`RSHash("") = 0`, `JSHash("") = 0x4E67C6A7`).

| password | hashed string | 16-byte field (hex) | source |
|---|---|---|---|
| `8888` | `\t9e8040834b3a` | `09 39 65 38 30 34 30 38 33 34 62 33 61 00 00 00` | formula |
| (empty) | `\t0` | `09 30 00 00 00 00 00 00 00 00 00 00 00 00 00 00` | device special case |
| `admin` | `\t355762e276c5` | `09 33 35 35 37 36 32 65 32 37 36 63 35 00 00 00` | formula |
| `123456` | `\t9dd9ecfba905` | `09 39 64 64 39 65 63 66 62 61 39 30 35 00 00 00` | formula |

Plain form of `8888` (for comparison): `38 38 38 38 00 ... 00` (16 bytes).

A device MUST accept both forms (SPEC-003-R005).
