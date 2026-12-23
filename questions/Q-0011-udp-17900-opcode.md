# Q-0011 - UDP 17900 request opcode and 240-byte response layout

- **Status:** answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-001
- **Doc affected:** docs/protocol/99-open-points.md

## Question

Request opcode(s) and the full 240-byte response layout; does a write path exist?

Cross-reference: Stage 3.

## Answer

(2026-12-23)

- Request: `00 00 <seq u16 LE> 08 00 00 00` (type 0, sub 0, len 8 = whole packet).
- Response: type 5, sub 0, len 240 (8 header + 232 payload), from port 17900;
  full payload table (IPv4/mask/gw/DNS 0x0c-0x18, MAC 0x1c, model 0x24, four
  32-byte server slots 0x34-0x94, UID 0xb4, name 0xd4, password 0xda).
- Write path: type 3 on the same port is the Wi-Fi provisioning family (SPEC-009
  section 2); an iVVFCam device answers it only in AP mode and never exposes the
  password (SPEC-001-R010/R011).

- Resulting spec change: SPEC-001-R013, R014
- Resulting doc change: docs/protocol/10-discovery.md section 2
- Vector added/updated: none (UID-bearing reply stays device-specific)
