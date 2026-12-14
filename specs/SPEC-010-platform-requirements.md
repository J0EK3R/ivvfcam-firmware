# SPEC-010 - Platform requirements (stub)

This spec will state what the platform must provide for a clean-room iVVFCam
firmware: RTOS/timers, number of UDP sockets, flash/SD/codec/sensor interfaces and
a RAM/CPU budget derived from observed behaviour. It is a **stub** for a later
phase (it needs measurements and the toolchain decision).

## Known inputs so far (non-normative until this spec is completed)

- **SoC:** Beken BK7256 (RISC-V); platform provides an RTOS, a TCP/IP stack, FatFs,
  a BLE stack and a key/value flash store (see
  [../docs/hardware/11-soc-bk7256.md](../docs/hardware/11-soc-bk7256.md)).
- **Network sockets:** at least UDP 10104 (search), UDP 17900 (info), one dynamic
  UDP session port, the chunked-push channel, and optionally TCP 10105.
- **Timers:** heartbeat (2 s while streaming), receive timeout (~22 s at keepalive
  30), live-refresh (~6 s), ACK pacing (~40 ms) - see SPEC-003 / SPEC-002.
- **Media:** JPEG/MJPEG encode at 640x480 ~20 fps (~2.3 Mbit/s observed) and
  8 kHz IMA-ADPCM audio; an H.264 path for other variants.
- **Storage:** FatFs SD volume for recordings (`.avi`), the `upk/` update
  directory, `wifi.txt`, and factory/test files; an update/download staging
  partition plus the application and persistent-config regions.

## To be determined (`TBD-hardware` / later task)

- Concrete RAM and CPU budget; flash chip size and partition table.
- Sensor/ISP interface specifics (SPEC-/doc pages 13/14 planned).
- Exact socket count and buffer sizes under peak streaming + list + push.
