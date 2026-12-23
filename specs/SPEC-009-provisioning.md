# SPEC-009 - Wi-Fi provisioning

Normative Wi-Fi provisioning via the SD-card file and (summary) the network/AP
path. Background:
[../docs/protocol/71-sdcard-provisioning.md](../docs/protocol/71-sdcard-provisioning.md).

## 1. SD-card file provisioning

- **SPEC-009-R001 (MUST).** The device MUST read `1:/wifi.txt` (SD card root,
  lowercase name) once per boot during Wi-Fi station bring-up, when a card is
  mounted and ready.

### Grammar (ABNF)

```
wifi-file   = wifi-line pwd-line *other-line
wifi-line   = "wifi:" ssid EOL
pwd-line    = "pwd:" password EOL
ssid        = *VCHAR-SP            ; up to the end of line; not empty
password    = *VCHAR-SP            ; up to the end of line; may be empty
EOL         = CRLF / LF
VCHAR-SP    = %x20-FD              ; printable incl. space; trailing %x00-1F and
                                  ;   %xFE-FF are trimmed
other-line  = *OCTET EOL          ; ignored
```

- **SPEC-009-R002 (MUST).** Keys are lowercase and case-sensitive; `wifi:` MUST
  appear before `pwd:` (a `pwd:` before `wifi:` MUST be treated as missing).
- **SPEC-009-R003 (MUST).** Only trailing bytes <= 0x1F or >= 0xFE are trimmed;
  spaces MUST NOT be trimmed and there MUST be no leading trim (a space after the
  colon is part of the value). The parse buffer MUST be at least 256 bytes.
- **SPEC-009-R004 (MUST).** An empty password MUST be accepted (open network); an
  empty SSID MUST be rejected. Missing `wifi:` or missing `pwd:` MUST result in no
  change. For the "already configured" comparison only the first 32 password bytes
  are significant.

### Decision and storage

- **SPEC-009-R005 (MUST).** After a valid parse the device MUST choose:
  1. **no config** if the SSID is empty, or the pair equals the default template
     (`MY-WIFI` / `WF-PWD`) - store nothing, do not reboot;
  2. **already configured** if the pair equals the stored network - store nothing,
     do not reboot;
  3. **new config** otherwise - persist the SSID/key (and a tag entry) and reboot to
     join; the change takes effect after the reboot.
- **SPEC-009-R006 (MUST).** Applying an SD config MUST change only the Wi-Fi records
  (SPEC-008-R003); UID, P2P config, camera password and any cloud binding MUST be
  preserved.

### File lifecycle

- **SPEC-009-R007 (MUST).** If `wifi.txt` is missing or <= 8 bytes, the device MUST
  (re)create it with the default template `wifi:MY-WIFI\r\npwd:WF-PWD\r\n` (which is
  the "no config" case).
- **SPEC-009-R008 (MUST).** After a successful apply the device MUST NOT delete or
  rewrite `wifi.txt`; on the next boot the stored pair matches, so there MUST be no
  reboot loop.
- **SPEC-009-R009 (SHOULD).** Because the file stores credentials in plaintext on a
  removable card, a hardened firmware SHOULD warn and SHOULD support wiping the file
  after apply; the original keeps the file.

## 2. Network / AP provisioning

### Soft-AP parameters (reference unit)

| item | value |
|---|---|
| SSID | stored key `ap_Name` if set and non-empty; otherwise the device **UID** (e.g. `XXXXXXX-XXXXXXXXXXXX-XXXXXX`); max 32 characters |
| security | stored key `ap_key` unset/empty -> **open** network (factory state); `ap_key` of 7 or more characters -> passphrase = `ap_key` (WPA family; exact mode `TBD-hardware`); `ap_key` of 1..6 characters -> passphrase `88888888` |
| own address | `192.168.10.1`, netmask `255.255.255.0` (gateway and DNS also announced as `192.168.10.1`) |
| client addressing | DHCP from the camera (soft-AP DHCP server); pool `TBD-hardware` |
| services on the AP side | the normal LAN protocol: UDP 10104 search, connect, control session (SPEC-001..005), plus UDP 17900 |

- **SPEC-009-R010 (MUST).** In AP mode the device MUST serve at `192.168.10.1/24`
  and accept provisioning there; the station credentials set this way MUST be
  stored in the same Wi-Fi records as the SD path. The AP SSID MUST follow the
  table above (UID unless overridden); the factory-state AP MUST be open unless an
  `ap_key` is configured.
- **SPEC-009-R011 (MUST).** Provisioning messages accepted on the AP side:
  1. **Session path (primary):** after a normal search + connect with the camera
     password, control class `0x0e` sub `3` "set Wi-Fi" with a 130-byte payload
     `char ssid[64]`, `char key[64]`, `u8 auth = 0`, `u8 enc = 0` (NUL-padded ASCII). Clients send
     it three times, then close the session; the camera stores the network and
     rejoins as a station.
  2. **UDP 17900 type 3 (unauthenticated fallback):** 8-byte header as SPEC-001-R013
     with type `0x03`; sub `0x00` query (8 bytes, no payload), sub `0x01` set config
     (152 bytes total: header + `char uid[32]` + `char ssid[64]` + `char key[32]` +
     16 zero bytes; uid/ssid/key NUL-terminated, so at most 31/63/31 characters),
     sub `0x02` config response (`u32` status at payload 0x00: 0 = in progress,
     non-zero = done; `char uid[32]` at payload 0x04), sub `0x03` scan start,
     sub `0x04` scan read, sub `0x05` scan data. Clients repeat set + query about
     every 3 s until answered. Which sub-types the reference camera honours is
     `TBD-hardware`; an iVVFCam firmware SHOULD implement only sub 0/1/2 and only
     while in AP mode (SPEC-001-R011).
  Golden vector for sub 1 (UID `FAKE123-000000000000-ABCDEF`, SSID `TestNet`, key
  `secret123`, seq 1): bytes 0x00..0x07 `03 01 01 00 98 00 00 00`, UID at 0x08,
  SSID at 0x28, key at 0x68, everything else zero, total 0x98 bytes.

## 3. Open items

- **SPEC-009-R012 (`TBD-hardware`).** Persistence across a power cycle without the
  card, hot-insert timing, and the exact SSID/password length limits are
  unconfirmed on hardware.
