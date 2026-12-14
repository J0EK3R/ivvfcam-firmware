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

## 2. Network / AP provisioning (summary)

- **SPEC-009-R010 (MUST).** In AP mode the device MUST serve at `192.168.10.1` and
  accept provisioning there; the station credentials set this way MUST be stored in
  the same Wi-Fi records as the SD path.
- **SPEC-009-R011 (`TBD-hardware`).** The exact AP-mode provisioning message format
  and the smart-config path are not specified in this phase.

## 3. Open items

- **SPEC-009-R012 (`TBD-hardware`).** Persistence across a power cycle without the
  card, hot-insert timing, and the exact SSID/password length limits are
  unconfirmed on hardware.
