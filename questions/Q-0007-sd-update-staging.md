# Q-0007 - SD update path: naming, size limit, log line, insert timing

- **Status:** partially-answered
- **Raised:** 2026-12-15
- **Spec affected:** SPEC-007-R007, R008
- **Doc affected:** docs/protocol/72-sdcard-firmware-update.md

## Question

Exact file-naming rules for the update file, size limit (= staging partition size), format of the update log line, and hot-insert timing.

Cross-reference: Related to T1a/T1b.

## Answer

(2026-12-23)

Naming, size, log lines answered; hot-insert latency `needs-hardware`.

- Directory `1:/upk`, any long file name containing `.bin` or `.Bin` (not
  `.BIN`); recommended `upk/upd_pk0.bin`.
- Size limit: whole file <= 0x187000 (1601536) bytes.
- Signature: byte 2 of the file = 0x80 (`20 20 80 0c`).
- UART log lines: `Try SDCard Update File <path> <n>`, `Start Update ...`,
  `ota write to 0x<addr>`, `Upgrade OK ! Reboot !`, ` -- Update pack OK`; errors
  `Invalid pack file type <path>!`, `Unknow PackHead`, `UPD Too Big <n>`,
  `Upgrade Error`; skip `File <path> is Updated!`.
- Scan runs from the SD task about 4 s after boot with a card mounted, and after a
  remount; the exact `UpdateLog.txt` line format and hot-insert latency need a card
  read after an update.

- Resulting spec change: SPEC-007-R007, R008, R021, R022
- Resulting doc change: docs/protocol/72-sdcard-firmware-update.md
- Vector added/updated: none
