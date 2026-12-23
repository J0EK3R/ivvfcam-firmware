# Q-0008 - Persistent key/value store keys and format

- **Status:** answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-008
- **Doc affected:** docs/hardware/12-memory-and-flash.md

## Question

Which key names and format are needed to keep the stock identity records (UID, P2P config, password, Wi-Fi, IR-LED) readable and write-compatible? Alternative: an explicit decision to treat the stock region as read-only and use an own store.

Cross-reference: Stage 2.

## Answer

(2026-12-23)

- Reference store = EasyFlash V3 environment at physical 0x3EB000, 8 KiB, text
  values; key list in SPEC-008 section 1a (`p2p_uid`, `p2p_sv1..4`, `p2p_svpwd`,
  `cam_pwd`, `WF_SSID`/`WF_Key`/`WF_tag`, `ap_Name`/`ap_key`, `ir_led`, ...).
- Backup identity: 200-byte record in sector 0x3E9000 framed by `ESNF`.
- Decision: the reference store is read-only for iVVFCam (import allowed, no
  writes); the SDK's default store address 0x3FC000 must not be used; own store
  location only after a flash read-back. Stage 1/2 keep settings in RAM/SD.

- Resulting spec change: SPEC-008-R012, SPEC-010-R002/R003
- Resulting doc change: docs/hardware/12-memory-and-flash.md
- Vector added/updated: none
