# 30 - Connection (connect handshake, link modes, keepalive)

After discovery, the client connects directly to the camera's session UDP port
(from the search reply). The connect exchange is `1TEG`; it returns a session id
used in every subsequent `2TEG` record. Byte order little-endian unless marked
**BE**; offsets absolute within the record.

## Connect request (`1TEG`, command 0x000d)

Sent to the camera LAN IP and session UDP port learned from the search reply.
48 bytes without a user name (64 bytes with one).

| off | size | type | meaning |
|---|---|---|---|
| 0x00 | 4 | char[4] | `"1TEG"` |
| 0x04 | 2 | u16 | 0x000d (LAN connect; 0x0004 = via server) |
| 0x06 | 2 | u16 | payload length: 0x0028 (0x0038 with user) |
| 0x08 | 4 | u32 | server id 0 (0 unless learned from a server) |
| 0x0c | 4 | u32 | server id 1 |
| 0x10 | 4 | u32 | server id 2 |
| 0x14 | 4 | u32 | client public IP (0 on LAN) |
| 0x18 | 2 | u16 | client public port (0) |
| 0x1a | 2 | u16 **BE** | client local UDP port |
| 0x1c | 4 | u32 (net order) | client local IPv4 address |
| 0x20 | 16 | char[16] | password (plain, or hashed form; see [40-authentication.md](40-authentication.md)) |
| 0x30 | 16 | char[16] | user name (only present when non-empty) |

Notes:
- The three server-id fields are **echoed from the search reply** (item +0x04 /
  +0x08). For a camera that is not server-logged-in they are 0; send what the
  search reply returned.
- At least one of the client public/local address fields must be non-zero: the
  camera sends media to the address given here.
- The password field is 16 bytes, NUL-padded. Both the plain form and the hashed
  form are accepted; see [40-authentication.md](40-authentication.md).

## Connect response (`1TEG`, command 0x000e)

92 bytes (payload 0x54).

| off | size | type | meaning |
|---|---|---|---|
| 0x08 | 4 | u32 | server id 0 (echo) |
| 0x0c | 4 | u32 | server id 1 (echo) |
| 0x10 | 4 | u32 | server id 2 (echo) |
| 0x14 | 4 | u32 | **result** (see table) |
| 0x18 | 4 | u32 | **session id** (1..8) - used in every `2TEG` record |
| 0x1c | 4 | u32 | echo of request public IP |
| 0x20 | 2 | u16 | echo of request public port |
| 0x22 | 2 | u16 **BE** | camera local port |
| 0x24 | 4 | u32 | camera LAN IP |
| 0x2e | 2 | u16 | online client count |
| 0x30 | 32 | char[32] | camera name / UID string |
| 0x50 | 4 | u32 | auth flag |

### Result codes (connect response, 0x14)

| value | meaning |
|---|---|
| 0 | OK (session established) |
| 1 | invalid ids / address |
| 2 | no free session slot (max 8 sessions) |
| 3 | password error |

A client error mapping typically also distinguishes offline (4), connection full
(5), talk busy (6), talk error (7), unavailable (8), access denied (9).

**Observed (2026-12-02):** connecting with the correct password returned result
0 and a session id; connecting with a wrong password returned result 3; the
camera accepts up to 8 concurrent sessions.

## After a successful connect

On result 0 the client immediately:

1. requests live media (control class 0x00 sub 1, mask bits: bit0 video, bit1
   audio - see [50-media.md](50-media.md)), and
2. on the LAN path sends a time sync (control class 0x15 sub 2).

## Link modes and connect order

Link modes seen in the protocol: offline, relay, P2P, LAN, and relay variants.
On the LAN the order is: search reply -> direct LAN connect (0x000d). Remote
access adds server-assisted (0x0004) connect and relay, which are out of scope.

In **AP mode** (the camera's own access point) the camera's address is
`192.168.10.1`, and a client accepts a direct connection only to that address.

## Keepalive and timeouts (LAN)

- **Heartbeat:** control class 0x02 sub 0, 8-byte payload `{u32 0, u16 counter,
  u16 0}`. Sent when the next-send timer expires: `max(2, keepalive/2 - 3)`
  seconds, and **every 2 s while media is active**.
- **Receive timeout:** any received `2TEG` record extends the session receive
  deadline to about `(keepalive + 5)/2 + 5` seconds on the LAN (about 22 s for a
  keepalive of 30). Expiry closes the session.
- **Live refresh:** the live request is re-sent if the camera-reported stream
  mask differs from the wanted mask, checked about every 6 s.

## Reconnect after reboot

Because the session UDP port changes when the camera service restarts, a client
must **re-run discovery on every reconnect** to learn the current port rather
than reusing the previous one (observed on the device).

## Teardown

Stopping the stream is done by setting the live mask to 0 (control class 0x00
sub 1 with mask 0). The session then closes after the receive timeout if no
further traffic is exchanged.
