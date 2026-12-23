# 99 - Open points

Unresolved or hardware-dependent items across the protocol docs. Each is marked
`TBD-hardware` in the relevant doc/spec. "How to verify" assumes a read-only probe
on a real camera on the LAN unless a destructive step is noted.

A prioritized, step-by-step plan to run these on a real camera (grouped by risk
and equipment) is in
[../hardware/21-hardware-test-plan.md](../hardware/21-hardware-test-plan.md).

## Discovery / identity

- **UDP-17900 request opcode(s):** resolved - type 0 / sub 0 / len 8 (see
  [10-discovery.md](10-discovery.md) section 2). Open only: meaning of payload
  fields 0x00 and 0x22.
- **UDP-17900 write/apply path reachability:** the device-info structure also has a
  consumer that can apply name/password/network fields; whether that is reachable
  unauthenticated over UDP-17900 (vs. only during provisioning) is unknown.
  *Verify:* carefully, in a lab, with a reset unit.

## Transport / connection

- **TCP 10105 (`3TEG`):** closed on the reference unit; open on others?
  *Verify:* port probe + capture whether a client upgrades to TCP.
- **Password form accepted:** both plain and hashed are documented as accepted;
  confirm which the firmware accepts on a given unit. *Verify:* one connect each.
- **Lock-out after repeated wrong passwords:** behaviour unknown. *Verify:* a few
  wrong attempts (mind any lock-out).
- **Keepalive tolerances:** exact timeout window under jitter/loss.

## Media

- **NAK / retransmit behaviour under packet loss:** on a loss-free LAN the stream
  did not depend on ACKs for ~20 s; loss behaviour untested. *Verify:* induce loss.
- **I-frame request record:** 28-byte layout not decoded (H.264 variants).
- **Sub-stream (channel != 0):** whether a second stream exists.
- **H.264 / Opus variants:** out of scope for the BK7256 firmware (SPEC-004-R012);
  relevant only for peers talking to other family members.

## Control classes / SD card

- **Record time-slot schedule bit layout** (class 0x0f, 0x1c..0x6f): read
  all-`0xFFFFFFFF` on both sampled units, so per-slot meaning is undetermined.
  *Verify:* set a partial schedule in a client, then read it back.
- **SD status sentinels `-1/-2/-3`:** not observed (no-card read as `0/0`, quick
  format too fast). *Verify:* read with no card / an unformatted card.
- **Thumbnail (class 0x0f sub 8):** returned nothing on the reference unit; treat as
  unsupported there. *Verify:* on another unit.
- **Download resume semantics** (class 0x0f sub 6/7): confirm the `param`/offset
  resume rules over a full file.

## Update

- **Online self-download trigger (class 0x1a sub 3):** accepted but not acted upon
  on the reference build. *Verify:* on other builds whether sub 3 starts a fetch.
- **Chunked session-push (0xda95):** device-side writer present; whether a client
  drives it for this variant is unknown.
- **SD custom-image boot / bootloader AES key:** whether a self-packaged image
  encrypted with the packager default key boots is unconfirmed (the single biggest
  unknown for custom firmware). *Verify:* flash a stock image first (no key risk),
  then a minimally-marked self-packaged image, with a wired console attached.
  The package format itself is fully specified (SPEC-007 section 1a); for the SD
  path the package must start with `20 20 80 0c`.

## State / power

- **Sleep thresholds and wake path** on a WAN-blocked LAN.
- **Factory-reset scope** (what is kept vs cleared, e.g. stored server ids).

See also [../hardware/20-hardware-test-results.md](../hardware/20-hardware-test-results.md)
for the hardware-side open items and the dated observations behind these points.
