# SPEC-003 - Session: connect, authentication, keepalive, teardown

Normative connect handshake and session lifecycle. Background:
[../docs/protocol/30-connection.md](../docs/protocol/30-connection.md) and
[../docs/protocol/40-authentication.md](../docs/protocol/40-authentication.md).
Byte order little-endian unless marked **BE**.

## 1. Connect request (`1TEG` 0x000d)

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | char[4] | `"1TEG"` |
| 0x04 | 2 | u16 | 0x000d (LAN) |
| 0x06 | 2 | u16 | 0x0028 (0x0038 with user) |
| 0x08 | 4 | u32 | server id 0 |
| 0x0c | 4 | u32 | server id 1 |
| 0x10 | 4 | u32 | server id 2 |
| 0x14 | 4 | u32 | client public IP (0 on LAN) |
| 0x18 | 2 | u16 | client public port (0) |
| 0x1a | 2 | u16 **BE** | client local UDP port |
| 0x1c | 4 | u32 (net) | client local IPv4 |
| 0x20 | 16 | char[16] | password (plain or hashed) |
| 0x30 | 16 | char[16] | user (only if non-empty) |

## 2. Connect response (`1TEG` 0x000e)

| off | size | type | meaning |
|---|---|---|---|
| 0x08..0x10 | 3x4 | u32 | echoed server ids |
| 0x14 | 4 | u32 | result (0 OK, 1 invalid ids/addr, 2 no slot, 3 password error) |
| 0x18 | 4 | u32 | session id (1..8) |
| 0x1c | 4 | u32 | echo public IP |
| 0x20 | 2 | u16 | echo public port |
| 0x22 | 2 | u16 **BE** | camera local port |
| 0x24 | 4 | u32 | camera LAN IP |
| 0x2e | 2 | u16 | online client count |
| 0x30 | 32 | char[32] | camera name/UID |
| 0x50 | 4 | u32 | auth flag |

## 3. Requirements

- **SPEC-003-R001 (MUST).** The device MUST accept a LAN connect request on its
  session UDP port and MUST NOT require any server to be reachable.
- **SPEC-003-R002 (MUST).** The device MUST echo the three server-id fields from
  the request into the response; a client sends the values from the search reply
  (0 when the device is not server-logged-in).
- **SPEC-003-R003 (MUST).** The device MUST reject a request where both the public
  and local client address fields are 0 (result 1), because it needs a destination
  for media.
- **SPEC-003-R004 (MUST).** Password check: with no user name, the device MUST
  compare the 16-byte password field against its stored password; with a user name
  it MUST validate the (user, password) pair. On mismatch it MUST return result 3.
- **SPEC-003-R005 (MUST).** The device MUST accept **both** password forms: plain
  (NUL-padded) and hashed (`\t` + lowercase hex). The hash is defined in
  [../docs/protocol/40-authentication.md](../docs/protocol/40-authentication.md);
  vectors in [vectors/password-hash.md](vectors/password-hash.md). **Special case:**
  the empty password is encoded as the literal `\t0`, **not** by the hash formula
  (the formula for an empty input would give `\t4e67c6a7`).
- **SPEC-003-R006 (MUST).** The device MUST support up to **8** concurrent sessions
  (ids 1..8); when none are free it MUST return result 2.
- **SPEC-003-R007 (MUST).** On result 0 the device MUST include a fresh session id
  that the peer then places in every `2TEG` record of the session.
- **SPEC-003-R008 (SHOULD).** The device SHOULD rate-limit or lock out repeated
  wrong-password attempts. The exact original behaviour is `TBD-hardware`; a
  hardened firmware SHOULD define a back-off (e.g. increasing delay after N fails).
- **SPEC-003-R009 (MUST).** The default stored password MUST be `8888` on a
  factory device.

## 4. Keepalive and timeouts (state/timers)

| timer | default | meaning |
|---|---|---|
| T_hb | `max(2, keepalive/2 - 3)` s; **2 s while media active** | heartbeat send interval (class 0x02 sub 0) |
| T_rx | `(keepalive + 5)/2 + 5` s (≈22 s for keepalive 30) | receive timeout; any `2TEG` record resets it |
| T_live | ~6 s | re-send live request if the reported mask differs |

- **SPEC-003-R010 (MUST).** The device MUST treat any received `2TEG` record as
  session liveness and MUST close a session whose receive timeout (T_rx) expires.
- **SPEC-003-R011 (MUST).** The peer MUST send heartbeats at T_hb (2 s while media
  is active). The heartbeat payload is `{u32 0, u16 counter, u16 0}`.

## 5. Session state machine

```
            connect req (0x000d)
  [IDLE] ----------------------> [AUTH]
   ^                               | password ok + free slot
   | T_rx expiry / teardown        v
   |                            [ONLINE] --(live mask != 0)--> streaming
   |                               |  ^                               |
   +-------------------------------+  +----(live mask == 0)-----------+
```

- Entry to ONLINE assigns a session id (1..8). Wrong password -> result 3 (stay
  IDLE). No free slot -> result 2.
- **SPEC-003-R012 (MUST).** Teardown: on receiving a live request with mask 0 the
  device MUST stop streaming; the session MUST then close after T_rx if idle.

## 6. Reconnect

- **SPEC-003-R013 (MUST).** The device MAY change its session UDP port across a
  service restart/reboot; a peer MUST re-run discovery to learn the current port on
  every reconnect.
