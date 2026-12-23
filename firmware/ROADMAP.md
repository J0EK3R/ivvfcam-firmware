# Roadmap

A stage is coded only when its gap questions (see `../questions/README.md`) are
closed. **Stage 1 is the go/no-go gate** for the whole project: if the
bootloader rejects self-packaged images, development continues with wired
flashing only and the SD/OTA route for custom images is parked.

| Stage | Goal | Specs needed | Test method |
|---|---|---|---|
| 0 | Host-only RBL packer/verifier, host tests, CI - **done** | SPEC-007 R001-R006, `vectors/ota-image.md` | host tests green |
| 1 (GATE) | Full stock flash backup; hello image boots via wired flash, then via RBL on SD - **image built (task 112), awaiting hardware result** | SPEC-007 R004/R007/R012/R013, SPEC-010 | boot banner on UART; stock reflash proven on both routes |
| 2 | Platform layer: log, timers, SD mount, read-only kv, Wi-Fi join via `wifi.txt` - **image B built (task 112, no persistence), awaiting hardware result** | SPEC-009, SPEC-008, SPEC-010 | UART log; camera answers ping |
| 3 | Discovery responders - **image B built (task 112, test identity), awaiting hardware result** | SPEC-001 | conformance rows SPEC-001 with a test peer |
| 4 | Transport + session + reboot control | SPEC-002, SPEC-003, SPEC-005 | conformance rows 002/003, 005-R006 |
| 5 | Control dispatcher, IR-LED, config persistence | SPEC-005, SPEC-008 | conformance rows 005/008 |
| 6 | Live MJPEG + ADPCM stream | SPEC-004 | frame decodes at 640x480, rate and bitrate targets |
| 7 | SD card: status, record, list, download, playback, format | SPEC-006 | conformance rows SPEC-006 |
| 8 | Update paths in our firmware, hardening | SPEC-007 | rows SPEC-007; power-fail test only on a wired-recoverable unit |
| 9 | Provisioning AP mode, sleep/power, soak | SPEC-009, SPEC-008 | rows SPEC-009, long soak |
