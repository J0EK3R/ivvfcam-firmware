# 71 - Wi-Fi provisioning via an SD-card file

The camera can be joined to a Wi-Fi network by placing a text file named
**`wifi.txt`** in the **root** of the SD card. This is independent of the
app/AP-mode provisioning and writes the same stored credentials.

## File location and trigger

- Path: `1:/wifi.txt` (SD card root, lowercase name).
- The file is read **once per boot** during Wi-Fi station bring-up, provided a
  card is mounted and ready. It is not read on a dedicated insertion interrupt; a
  card inserted after Wi-Fi is already up is expected to be picked up only at the
  next bring-up pass (`TBD-hardware` for exact hot-insert timing).

## Grammar

Two lines; keys are **lowercase** and **case-sensitive**; the `wifi:` line must
come **before** the `pwd:` line.

```
wifi:<ssid>
pwd:<password>
```

- Line endings: CRLF or LF both work.
- The SSID is the text after `wifi:` up to the end of its line; the password is
  the text after `pwd:` up to the end of its line.
- **Trimming:** only trailing bytes with value <= 0x1f or >= 0xfe are stripped.
  Spaces are **not** trimmed and there is **no** leading trim - a space right
  after the colon becomes part of the value.
- The parse buffer is 256 bytes (the whole file is read into it).
- An **empty password** is allowed (open network: `pwd:` with nothing after it).
  An **empty SSID** is rejected.
- A missing `wifi:` or a missing `pwd:` (including a `pwd:` placed before `wifi:`)
  is rejected (no change applied). Extra lines/keys are ignored.
- For the "already configured" comparison, only the first **32** password bytes
  are significant.

## Decision and storage

After a successful parse the camera chooses one of:

1. **Defaults / NULL:** empty SSID, or SSID = `MY-WIFI` **and** password =
   `WF-PWD` -> treated as "no config"; nothing stored, no reboot.
2. **Already configured:** the parsed pair equals the stored network -> nothing
   stored, no reboot (so no reboot loop; the card may stay inserted).
3. **New config:** otherwise the camera stores the credentials persistently
   (dedicated SSID / key / tag entries) and **reboots** to join the new network.
   The change takes effect after the reboot, not live.

The stored credentials survive across reboots; applying an SD config only
**replaces the stored network**. It does **not** change the device identity (UID,
P2P configuration, camera password, cloud binding) - those live in separate
persistent entries and are not touched here.

## File lifecycle

- If `wifi.txt` is **missing or <= 8 bytes**, the camera (re)creates it with the
  default template `wifi:MY-WIFI\r\npwd:WF-PWD\r\n`. This template is not applied
  (it is the "no config" case) and advertises that the feature exists.
- After a successful apply the file is **not** deleted or rewritten. On the next
  boot it is reparsed, but now the stored pair matches (case 2), so there is no
  reboot loop.

## Security note

Credentials sit in **plaintext** on a removable FAT card. Anyone with physical
access to the card can read the Wi-Fi SSID/password, or drop in their own
`wifi.txt` to move the camera onto a different network at the next boot (no auth,
no signature on the file).

## Observed behaviour

**Observed (2026-12-09):** a camera was provisioned purely via an SD-card
`wifi.txt`; it then joined the LAN and became reachable over the session (it
answered a read-only probe). Persistence across a power cycle without the card,
hot-insert timing, and the exact length limits remain `TBD-hardware`.

## User procedure

1. FAT32-format the card. In the root create `wifi.txt` (lowercase).
2. Two lines, lowercase keys, `wifi:` first, no leading space after the colon:
   ```
   wifi:YourSSID
   pwd:YourPassword
   ```
   (open network: leave the password empty). Do not use `MY-WIFI` / `WF-PWD`.
3. Insert the card and power on. The camera joins and reboots only if the pair
   differs from the stored network.
4. Remove or wipe `wifi.txt` afterwards (plaintext credentials).
