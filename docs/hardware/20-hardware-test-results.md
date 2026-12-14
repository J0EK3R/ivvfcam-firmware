# 20 - Hardware test results (observed behaviour)

Dated observations from real cameras on the local network. These are the
observations behind the facts in the protocol docs; items still open are listed at
the end and in [../protocol/99-open-points.md](../protocol/99-open-points.md).

## 2026-12-02 - discovery, connect, streaming, LAN-only

Camera: a battery mini-camera (device-type 0x88), firmware 1.5.12.

- **Ports:** a full TCP port scan found **no open TCP port** (including TCP 10105
  and TCP 80) while idle; the camera serves only the UDP P2P session on demand. So
  there is **no RTSP, no ONVIF, no HTTP** on this unit.
- **Discovery:** unicast and broadcast `1TEG` searches on UDP 10104 both answered
  with a 76-byte reply (UID, LAN IP, session UDP port carried big-endian, hash
  level 1). The UDP-17900 device-info responder also answered (240-byte response).
- **Session port is dynamic:** the session UDP port changed across a factory reset
  and again after a settings change (four different values observed), so a client
  must re-run discovery on every reconnect.
- **Connect / auth:** the default password `8888` was accepted (connect result 0,
  a session id, up to 8 sessions); a wrong password returned result 3.
- **Streaming:** the live request returned a media-parameters response
  (640x480, nominal 20 fps, video codec MJPEG, audio 8 kHz/16-bit/1-ch IMA-ADPCM).
  A 20 s capture reassembled ~287 complete MJPEG frames (~14.4 fps, avg ~20 KB/
  frame, ~2.3 Mbit/s) plus continuous audio; a decoded frame was a valid 640x480
  JPEG. With ACKs disabled on a loss-free LAN the rate was essentially unchanged
  over ~20 s.
- **Sleep:** after a session the battery camera went to sleep and stopped answering
  discovery/connect for >5 minutes (ping still answered at high latency); disabling
  sleep kept it reachable and port-stable.
- **LAN-only (WAN blocked):** with all WAN traffic from the camera blocked, the
  camera was still discoverable, accepted the password, and streamed MJPEG + audio
  at the same rate, and stayed reachable. **LAN-only operation works.**

## 2026-12-09 - SD card (two cameras, read-only unless noted)

- **SD config (class 0x0f sub 0):** `nRecMode = 2` (schedule), 640x480,
  `nRecLong = 3`, record-audio and loop on; the record time-slot schedule block
  read all-`0xFFFFFFFF`.
- **SD capacity unit = MB:** a ~32 GB card reported 30434 / 29315 MB; a no-card
  unit reported `0 / 0`.
- **`nRecStatus`:** 1 while recording, 0 when idle.
- **IR-LED schedule (class 0x13 sub 1):** a unit with a schedule reported
  `mode = 2`, `SCH_0 = 0x001FFFFF`, `SCH_1 = 0`, `SCH_2 = 0xFFFFE000`, decoding to
  IR-LED ON 19:15 / OFF 05:15; a unit without a schedule reported `mode = 0` and
  all-zero words.
- **Wi-Fi provisioning via `wifi.txt`:** a camera was provisioned purely by an
  SD-card `wifi.txt`; it then joined the LAN and became reachable.
- **File list (class 0x0f sub 2):** delivered as reliable type-3 frames carrying a
  control datagram. A 6-recording list decoded cleanly (AVI container, index DB
  `1:/recdata.db`, `time_t` = camera local wall clock, `Size` in bytes,
  `RecEnd-RecStart = 180 s` at `nRecLong = 3`). A 67-recording list came as 8
  fragments (total 7276 bytes); fragment 0 held 9 complete entries - the "only 9"
  reassembly boundary.
- **Playback (class 0x0f sub 3/5):** streamed MJPEG over the reliable channel at
  ~12-13 fps, like live.
- **Download (class 0x0f sub 6/7):** chunked, client-driven; first chunk offset 0,
  length 896, AVI `RIFF` header at the start; the RIFF size field is an oversized
  placeholder - use the list `Size`.
- **Thumbnail (class 0x0f sub 8):** no reply on this build - treat as unsupported.
- **Quick format (class 0x0f sub 4, destructive test):** completed in under ~2 s,
  free space returned to full, no reboot / no session drop, recording resumed; the
  `-1/-2/-3` status sentinels did not appear.

## Board (own teardown photos, 2026-12-06)

See [10-board.md](10-board.md) and [img/README.md](img/README.md): Beken BK7256
QFN SoC, central lens, electret mic, crystal, micro-USB, microSD, unused FPC
connector, LiPo battery, wire antenna, IR-cut/IR-LED assembly in the front
housing, status LED, reset action. No speaker.

## Open items (`TBD-hardware`)

- UART/boot-log pads not identified; wired flashing/backup path not mapped.
- SD `-1/-2/-3` status sentinels not observed; max card size / exFAT support
  unknown.
- Whether a self-packaged image using the packager default AES key boots
  (biggest unknown for custom firmware).
- Record time-slot schedule per-slot bit meaning (read all-ones on both units).
- Online self-download trigger (class 0x1a sub 3) on other builds; chunked push
  driven by any client; NAK/retransmit under packet loss; sleep thresholds and
  factory-reset scope.
