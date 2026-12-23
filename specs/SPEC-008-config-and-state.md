# SPEC-008 - Persistent config and device state

Normative persistent storage and power/sleep behaviour. Background:
[../docs/protocol/90-state-and-records.md](../docs/protocol/90-state-and-records.md).

## 1. Persistent records

The device keeps named entries in a non-volatile key/value store, separate from
the application image (not touched by an application-only update).

| record | written by | default | notes |
|---|---|---|---|
| UID | factory / provisioning | per device | plus a backup copy in a separate area |
| P2P server list / P2P password | factory / config | vendor defaults | used for remote access |
| camera password | connect-time change / reset | `8888` | the LAN connect password |
| Wi-Fi SSID / key / tag | provisioning | unset | the joined network |
| IR-LED setting | control class 0x13 | off | night-vision schedule |

### 1a. Reference key/value store (format and keys)

The reference unit stores these records in an **EasyFlash V3** environment (the
EasyFlash library's classic "ENV" format: a single key=value area with an ENV
CRC-32) located at physical flash `0x3EB000`, size `0x2000` (8 KiB), inside the
user-data partition (SPEC-010 section 1). Values are stored as text. Key names
(case-sensitive). Only the keys marked with a content description matter for
interoperability; the value format of the others is not specified:

| key | content |
|---|---|
| `p2p_uid` | device UID |
| `p2p_sv1` .. `p2p_sv4` | P2P server strings |
| `p2p_svpwd` | P2P server password |
| `dev_mod` | identity-related record, also kept in the backup copy (content not specified) |
| `cam_pwd` | camera (LAN connect) password; unset = default `8888` |
| `cam_nam` | camera name (not specified further) |
| `cam_cfg` | not specified |
| `WF_SSID`, `WF_Key`, `WF_tag` | stored Wi-Fi network (SSID, key, tag; tag value 128 after an SD `wifi.txt` apply) |
| `ap_Name`, `ap_key` | access-point name / key overrides (SPEC-009 section 2) |
| `ir_led`, `ir_sch` | IR-LED setting (class 0x13); `ir_sch` content not specified |
| `vdo_chn`, `vdo_flp`, `vdo_brs`, `vdo_cst`, `vdo_pwr` | video settings (not specified) |
| `sdr_mod`, `sdr_chn`, `sdr_len`, `sdr_tag`, `sdr_sch` | SD recording settings (not specified) |
| `alm_tag`, `alm_mvd`, `alm_vod`, `alm_itv`, `alm_sch` | alarm settings (not specified) |
| `rbt_tms`, `is_pwdn` | not specified |

A backup copy of the identity (UID, P2P servers, P2P password, `dev_mod`) is kept in
a separate 200-byte record in the flash sector at physical `0x3E9000` (same
partition), framed by the ASCII marker `ESNF` at record offsets 0x00 and 0xC4; the
firmware can restore the identity from it.

- **SPEC-008-R012 (MUST, decision).** The iVVFCam firmware treats the reference
  store as **read-only**: it MAY read it (to import UID, Wi-Fi and camera password
  on first boot) but MUST NOT write, erase or re-format it (SPEC-010-R002). Own
  settings go to an own store whose location is fixed only after a flash
  read-back (SPEC-010-R003). Stage-1/2 images keep all settings in RAM or on the SD
  card.

- **SPEC-008-R001 (MUST).** The device MUST load the camera password from its
  persistent record at boot into a single in-memory value used for connect
  authentication; if the record is unset it MUST fall back to the default `8888`.
- **SPEC-008-R002 (MUST NOT).** That in-memory password value MUST NOT be copied
  into any discovery/info response (reinforces SPEC-001-R010).
- **SPEC-008-R003 (MUST).** Provisioning (SD `wifi.txt` or AP mode) MUST write only
  the Wi-Fi records; it MUST NOT change UID, P2P config or the camera password.
- **SPEC-008-R004 (MUST).** Changing the camera password (manage-password control
  class 0x12) MUST persist it to the camera-password record.
- **SPEC-008-R005 (MUST).** A factory reset MUST return the camera password to
  `8888`. The exact scope of what else a reset clears vs. keeps (e.g. stored server
  ids) is `TBD-hardware`.

## 2. Runtime state

- **SPEC-008-R006 (MUST).** The device MUST track up to 8 sessions, each with its
  own keepalive/receive-timeout state (SPEC-003).
- **SPEC-008-R007 (MUST).** `nRecStatus` MUST reflect recording (0 idle / 1
  recording); the in-progress clip MUST be excluded from the file list until closed
  (SPEC-006).

## 3. Power / sleep state machine

```
   [ACTIVE] --(idle, sleep enabled)--> [SLEEP]
      ^                                   |
      +--(button press / wake trigger)----+
```

- **SPEC-008-R008 (MUST).** When sleep is enabled and the device is idle (battery
  variants) it MAY enter a low-power state in which it stops answering discovery/
  connect/UDP-17900 until woken (button or, for cloud units, the server path). With
  sleep disabled the device MUST stay reachable and port-stable.
- **SPEC-008-R009 (MUST).** Sleep applies only in station mode; AP mode MUST NOT
  sleep.
- **SPEC-008-R010 (`TBD-hardware`).** Exact sleep thresholds, the wake path on a
  WAN-blocked LAN, and the factory-reset scope are unconfirmed.

## 4. Time

- **SPEC-008-R011 (MUST).** The device MUST accept a time sync (control class 0x15
  sub 2) and keep a wall clock; recording timestamps (`RecStart`/`RecEnd`) are
  stored as the device's local wall-clock `time_t` (no timezone applied).
