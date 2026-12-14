# Glossary and conventions

## Byte order and offsets

- **Little-endian (LE):** default for all multi-byte integer fields. The least
  significant byte is stored first.
- **Big-endian (BE):** used for a few specific fields (noted explicitly, e.g. the
  session UDP port in a discovery reply). Most significant byte first / network
  order.
- **Offset numbering:** byte 0 is the first byte of the record (the first byte of
  the four-character magic), unless a table states a different base (for example
  "payload offset", counted from the first byte after a header).
- **Bit numbering:** where a value is a bit mask, LSB-first within each 32-bit
  word (bit 0 is the least significant bit) unless stated otherwise.

## Units

- Times/timeouts are in **seconds** unless stated. Frame timestamps are in
  **milliseconds** (camera uptime). Record clip length (`nRecLong`) is in
  **minutes**. SD capacity (`SDCardSize`/`SDCardFree`) is in **megabytes (MB)**.
- Sizes in byte tables are in bytes; the file-list entry `Size` field is in
  **bytes**.

## Core terms

| Term | Meaning |
|---|---|
| **UID** | Device identifier string (e.g. a `-`-separated form). Entered by scan, manually, or picked from a discovery reply. No account is required to use a camera. |
| **TEG magic** | The four-character record magic. The protocol uses `0TEG`, `1TEG`, `2TEG`, `3TEG` for different layers (see below). |
| **1TEG** | Discovery / connect-setup layer on the LAN (UDP broadcast search and the connect request/response). |
| **2TEG** | Session layer: once connected, all control commands, control responses, A/V fragments and ACK/NAK records are `2TEG` records on the session UDP socket. |
| **3TEG** | Optional TCP wrapper that carries `2TEG` records over a reliable TCP stream. |
| **Record** | One protocol unit: a 4-byte magic, a 2-byte type, a 2-byte length, then the body. One UDP datagram may contain several records back to back. |
| **Record type** | Field in the `2TEG` header: 0 NAT hole punch, 1 control command, 2 control response, 3 A/V frame fragment, 4 ACK/NAK, 6 transparent data. |
| **Class / sub** | A control command (`2TEG` type 1) is addressed by a numeric **class** and a **sub**-opcode, followed by a length `n` and `n` payload bytes. |
| **Session id** | Returned by the connect response (1..8); present in every `2TEG` record of that session. |
| **Reliable frame** | A `2TEG` type-3 record used not only for A/V but also to carry large control replies (e.g. the SD-card file list), fragmented and acknowledged. |
| **Keystream / whitening** | Not used on the LAN session: control and media payloads are sent in clear (no session encryption). |
| **IR-LED** | Night-vision illuminator; has its own weekly on/off schedule (control class 0x13), distinct from the record schedule. |
| **IR-cut** | Mechanical infrared-cut filter in the lens path; its state follows the IR-LED/night mode. |
| **AP mode** | The camera's own Wi-Fi access point, used for provisioning; the camera's address in this mode is `192.168.10.1`. |
| **STA mode** | The camera joined to an existing Wi-Fi network as a station. |
| **RBL image** | The container format of a firmware update image (header + encrypted, compressed body). |

## Confidence / status markers used in the docs

- Facts are stated plainly; where something is **not yet confirmed on real
  hardware**, it is marked `TBD-hardware` and listed in
  [protocol/99-open-points.md](protocol/99-open-points.md) and/or
  [hardware/20-hardware-test-results.md](hardware/20-hardware-test-results.md).
- Dates (e.g. "observed 2026-12-09") give when a behaviour was seen on a camera.
