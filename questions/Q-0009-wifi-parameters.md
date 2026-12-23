# Q-0009 - Wi-Fi STA/AP parameters and wifi.txt syntax

- **Status:** partially-answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-009 (R012), SPEC-010
- **Doc affected:** docs/protocol/

## Question

Country code, channel, power save, supported security modes, hostname/DHCP behaviour, and the exact wifi.txt syntax.

Cross-reference: Stage 2.

## Answer

(2026-12-23)

- `wifi.txt` syntax: fully specified in SPEC-009 section 1 (unchanged).
- Station security: the platform's Wi-Fi stack offers open, WPA-TKIP, WPA-AES,
  WPA2-TKIP, WPA2-AES, WPA2 mixed, WPA3-SAE and WPA3/WPA2 mixed. The provisioning
  messages carry no security selection (SPEC-009-R011), so the mode follows the
  target network.
- Soft-AP parameters: SPEC-009 section 2 (Q-0022).
- Country code, channel plan, power save and DHCP hostname: not specified by the
  reference behaviour; an own image SHOULD keep the SDK defaults. Actual values
  `needs-hardware` (observe the DHCP request and the soft-AP beacon).

- Resulting spec change: SPEC-009 section 2
- Resulting doc change: none
- Vector added/updated: none
