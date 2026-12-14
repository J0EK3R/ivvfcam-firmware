# Vector - model-string version code (SPEC-007)

The online update check derives `CurrVer` from the numeric version before the
first space of the model string. For a version `a.b.c[.d]` the code is
`a<<24 | b<<16 | c<<8 | d`.

## Example (recomputed independently)

| version | computation | CurrVer (hex) | CurrVer (dec) |
|---|---|---|---|
| `1.5.12` | `1<<24 \| 5<<16 \| 12<<8 \| 0` | `0x01050C00` | 17107968 |
| `1.5.0` | `1<<24 \| 5<<16 \| 0<<8 \| 0` | `0x01050000` | 17104896 |

The query uses `CurrVer` together with the device tag (`UPKTypeString`, the last
word of the model) and a numeric `UPKType` derived from that tag. The "only
upgrade" rule is enforced by the server (a current-or-newer `CurrVer` yields "no
update"); the device applies any CRC-valid image it is given (see SPEC-007).
