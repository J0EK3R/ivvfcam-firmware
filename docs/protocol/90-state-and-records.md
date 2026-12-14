# 90 - Device state and persistent records

This page gathers the device-state model: what is stored persistently, what is
runtime state, and the sleep/password behaviour.

## Persistent configuration (non-volatile)

The camera keeps a set of named entries in a key/value environment in flash
(separate from the application image and not touched by an application-only
update). Known entries include:

| entry | meaning |
|---|---|
| UID | device identifier (per device) |
| P2P server list / P2P password | rendezvous/relay server configuration |
| camera password | the LAN connect password (default `8888`) |
| Wi-Fi SSID / key / tag | the joined network (written by provisioning) |
| IR-LED setting | night-vision configuration |

A separate backup area holds a backup copy of the UID.

- Provisioning (SD-card `wifi.txt` or AP mode) writes only the **Wi-Fi** entries;
  it does not change the UID, P2P config or camera password (see
  [71-sdcard-provisioning.md](71-sdcard-provisioning.md)).
- Changing the camera password persists it to the camera-password entry; a factory
  reset returns it to the default.

## The live password store

At boot the camera loads the camera password from its persistent entry into a
single in-memory store; if the entry is unset it falls back to the 4-digit factory
default. This **one** value is used both to authenticate connects **and** to fill
the UDP-17900 device-info response. Consequences:

- The device-info response (payload offset 0xda) discloses the **current**
  password, in clear, without authentication - setting a strong password changes
  the value handed out but does not hide it from the LAN (see
  [10-discovery.md](10-discovery.md) and [40-authentication.md](40-authentication.md)).
- A hardened re-implementation should keep the password out of any discovery
  response (`SPEC-001`).

## Runtime state

- **Session state:** up to 8 concurrent sessions (session ids 1..8), each with its
  own keepalive and receive-timeout bookkeeping (see
  [30-connection.md](30-connection.md)).
- **Recording state:** `nRecStatus` (0 idle / 1 recording); the clip currently
  being written is tracked separately and only listed after it closes.
- **Media state:** per-session wanted stream mask (video/audio), re-synced about
  every 6 s.

## Sleep / wake

Battery variants support a **sleep mode** (a dedicated control class exists for
it). When sleeping, the camera stops answering discovery/connect/UDP-17900 for a
while (observed: >5 minutes), with ping still answered at high latency (Wi-Fi power
save). It wakes via a button press or (for cloud-connected units) its server
connection. With sleep disabled in settings the camera stays reachable.

**Observed (2026-12-02):** a battery mini-camera went to sleep after a live
session and stopped answering for several minutes; disabling sleep kept it
reachable and port-stable.

Exact sleep thresholds, the wake path on a WAN-blocked LAN, and factory-reset
behaviour while WAN-blocked are `TBD-hardware`.

## Factory reset

A hardware reset action returns the camera to defaults (including the default
password `8888`). The exact scope of what a reset clears vs. keeps (e.g. stored
server ids) is `TBD-hardware`.
