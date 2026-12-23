# Q-0022 - AP-mode provisioning network parameters

- **Status:** answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-009
- **Doc affected:** docs/protocol/

## Question

SSID pattern, IP address, DHCP and the protocol spoken on the AP side.

Cross-reference: Stage 9.

## Answer

(2026-12-23)

- SSID: key `ap_Name` if set, else the device UID (max 32 characters).
- Security: `ap_key` unset -> open AP (factory state); `ap_key` >= 7 characters ->
  passphrase = `ap_key`; 1..6 characters -> `88888888`.
- Address 192.168.10.1/24 (gateway/DNS announced as the same address), clients
  by DHCP (pool `needs-hardware`).
- Protocol: normal search + connect + control class 0x0e sub 3 (set Wi-Fi,
  130-byte payload) as primary; UDP 17900 type 3 as unauthenticated fallback.

- Resulting spec change: SPEC-009-R010, R011
- Resulting doc change: none
- Vector added/updated: inline golden vector in SPEC-009-R011
