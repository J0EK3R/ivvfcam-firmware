# Q-0018 - H.264/Opus variants: in scope or not

- **Status:** answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-004
- **Doc affected:** docs/protocol/99-open-points.md

## Question

Decision whether H.264 and Opus variants are in scope for the firmware.

Cross-reference: Stage 6.

## Answer

(2026-12-23)

Decision: H.264 and Opus are **out of scope** for the BK7256 firmware. The
reference BK7256 firmware has no H.264/Opus path and streams MJPEG + IMA-ADPCM
only; those variants belong to other camera families of the protocol. The device
never declares them.

- Resulting spec change: SPEC-004-R012
- Resulting doc change: none
- Vector added/updated: none
