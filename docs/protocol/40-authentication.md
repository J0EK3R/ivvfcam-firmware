# 40 - Authentication and obfuscation

## Credential model

Access control on the LAN is a **password** carried in the connect request
(`1TEG` 0x000d, field at offset 0x20; see [30-connection.md](30-connection.md)).
There is no challenge/response and no session key. An optional user name may be
sent (field at 0x30); when present the camera validates the (user, password)
pair, otherwise it compares the password against its stored value.

- **Default password:** `8888` (four digits).
- The camera also has a separate "manage password" and a user list (distinct
  control classes), which are out of scope for the core connect flow.

**Observed (2026-12-02):** a factory-reset camera accepted the default password
`8888`; a wrong password returned connect result 3; the camera reports up to 8
concurrent sessions.

## Password field encoding

The 16-byte password field can carry either form; the camera accepts both:

- **Plain:** up to 15 characters, NUL-padded to 16 bytes.
- **Hashed:** a tab character `\t` (0x09) followed by a lowercase hexadecimal
  string, NUL-padded to 16 bytes. The **empty password is a device special
  case** that the device sends as `\t0` (not the value the formula would produce).

### Hash definition

The hashed form is `"\t" + hex(((RSHash(pwd) & 0xFFFF) << 32) | JSHash(pwd))`,
where the two 32-bit hashes are:

```
RSHash:  a = 0xF8C9 ; h = 0
         for each byte c of pwd:
             h = (h * a + c)   mod 2^32
             a = (a * 0x5C6B7) mod 2^32
         result = h

JSHash:  h = 0x4E67C6A7
         for each byte c of pwd:
             h = h XOR ((h << 5) + c + (h >> 2))   (32-bit wrap)
         result = h
```

The 48-bit value `(RSHash & 0xFFFF) << 32 | JSHash` is printed as lowercase hex
with no leading zeros, prefixed by the tab.

### Reproducible test vectors

The three non-empty rows below were recomputed independently from the formula; the
empty-password row is a **device special case** (`\t0`), not a formula output (the
formula would give `\t4e67c6a7`). See
[../../specs/vectors/password-hash.md](../../specs/vectors/password-hash.md).

| password | hashed string | 16-byte field (hex) | source |
|---|---|---|---|
| `8888` | `\t9e8040834b3a` | `09 39 65 38 30 34 30 38 33 34 62 33 61 00 00 00` | formula |
| (empty) | `\t0` | `09 30 00 00 00 00 00 00 00 00 00 00 00 00 00 00` | device special case |
| `admin` | `\t355762e276c5` | `09 33 35 35 37 36 32 65 32 37 36 63 35 00 00 00` | formula |
| `123456` | `\t9dd9ecfba905` | `09 39 64 64 39 65 63 66 62 61 39 30 35 00 00 00` | formula |

## Encryption / obfuscation

- **No encryption on the LAN session.** Control and media payloads are sent in
  clear (for an H.264 variant the Annex-B start codes are directly visible;
  the reference variant streams MJPEG, see [50-media.md](50-media.md)).
- A custom block-cipher routine exists in the device, but it is used only for a
  UID licence check and for the smart Wi-Fi-config path, **not** for the LAN
  session.

## Security remarks

- The default password is four digits and travels either in clear or as an
  unsalted 48-bit hash - both are trivially replayable on the LAN.
- **The current password is also disclosed, unauthenticated, in the UDP-17900
  device-info response** (payload offset 0xda; see
  [10-discovery.md](10-discovery.md) and
  [90-state-and-records.md](90-state-and-records.md)). Setting a strong password
  does not hide it from the local network - it only changes the value handed out.
- Any host on the LAN can discover and attempt to connect.
- **Recommendation:** set a non-default password and keep the camera on an
  isolated VLAN/SSID. A hardened re-implementation should not expose the password
  over discovery (see `SPEC-001`) and should rate-limit/lock out repeated wrong
  passwords (behaviour after repeated failures is `TBD-hardware`).
