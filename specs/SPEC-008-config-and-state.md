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
