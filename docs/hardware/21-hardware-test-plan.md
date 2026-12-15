# 21 - Hardware test plan

## Purpose

This page turns the open `TBD-hardware` items into concrete, runnable tests on a
real iVVFCam so their answers can close gaps in the specifications. Each test is
**observational** on a reference camera on the local network (and, for a few
items, with an SD card or a wired console). Results feed back into the specs via
the clean-room question loop (see the end of this page).

Cross-references: open items are listed in
[../protocol/99-open-points.md](../protocol/99-open-points.md); the dated
observations gathered so far are in
[20-hardware-test-results.md](20-hardware-test-results.md).

## How to observe

Most behaviour is visible from the LAN: whether the camera answers discovery
(`1TEG` on UDP 10104, info on UDP 17900), what a control reply contains, whether
it reboots, or whether it appears on a different Wi-Fi. A few items additionally
need the device's debug UART (a 3.3 V USB-UART adapter) or a destructive action
(format, factory reset). Where a test prints to the debug UART, that console is
the clearest signal; without it, use the stated LAN-side proxy.

General equipment: a Linux/Windows host on the same L2 network as the camera
(UDP 10104 free on the host), a microSD card (FAT32), and - for the wired
items - a 3.3 V USB-UART adapter and basic tools to open the housing.

## Priority groups

- **Group A - safe, no special equipment** (LAN probes, SD card): T3, T4, T5, T6,
  T7, T8.
- **Group B - needs UART / teardown** (console or probing): T2.
- **Group C - risk of brick** (firmware write with a non-stock image): T1 (its
  first step is zero-risk; the custom step is Group C).

Run the safe items first. T1's custom step requires explicit go-ahead and a
wired console attached.

For the wired items (T1/T2), a concrete ordered bench procedure - open the
housing, find the UART pads, take a private full flash backup, rehearse the stock
re-flash, then attempt a first custom image, with a recovery path - is in the
stage-1 bring-up runbook [22-stage1-bringup.md](22-stage1-bringup.md).

---

## T1 - Does a self-packaged RBL image with the public default key boot?

- **Priority:** highest (biggest single unknown for custom firmware).
- **Answers / closes:** SPEC-007-R013, SPEC-007-R004/R005 (apply path), the
  "SD custom-image boot / bootloader key" open point in
  [../protocol/99-open-points.md](../protocol/99-open-points.md).
- **Background:** [../protocol/72-sdcard-firmware-update.md](../protocol/72-sdcard-firmware-update.md),
  [../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md),
  [17-debug-and-flashing.md](17-debug-and-flashing.md).

### T1a - stock re-flash (zero key risk, Group A)

- **Equipment:** FAT32 SD card.
- **Procedure:**
  1. On a FAT32 card, create a `upk/` directory and copy the **stock** packaged
     image (the current firmware's own update image) as `upk/upd_pk0.bin`
     (lowercase `.bin`).
  2. Ensure there is **no** `upk/UpdateLog.txt` on the card.
  3. Insert the card and power the camera on.
- **Expected:** the camera stages the image, reboots once shortly after boot,
  comes back on the same version; `upk/UpdateLog.txt` now lists the path, and a
  second boot with the same card does **not** re-flash (flash-once dedup).
- **Interpretation:** confirms the whole SD apply path and that the bootloader
  re-applies a valid RBL. If it does **not** come back even with the stock image,
  stop - our understanding of the apply path is wrong and T1b MUST NOT be tried.
- **Risk:** none (identical firmware).

### T1b - trivially-marked custom build (Group C, needs go-ahead + UART)

- **Precondition:** T1a succeeded on this exact unit, explicit go-ahead, and a
  UART console attached (so the bootloader log is visible on failure).
- **Equipment:** FAT32 SD card, UART console (see T2).
- **Procedure:** repack the **same** firmware body with only a 1-2 character
  visible model marker changed (a data-only edit; see
  [../protocol/11-uid-and-identity.md](../protocol/11-uid-and-identity.md) for the
  on-wire model-string slot), using the published packager key/IV
  ([../../specs/vectors/ota-image.md](../../specs/vectors/ota-image.md)). Copy as
  `upk/upd_pk0.bin`, delete `upk/UpdateLog.txt`, boot.
- **Expected (success):** reboots, comes back normally, and the UDP-17900 info
  reply shows the new marker in the model field. That the camera returns at all
  means the bootloader accepted the default-key image.
- **Expected (failure):** does not come back / enters recovery / no info reply ->
  the bootloader rejected the default-key image (key mismatch or a wrong RBL
  field). The staged image only ever sat in the update partition, so the old
  firmware should still be intact and the camera should boot stock.
- **Interpretation:** success confirms the public default key is the device key
  and unlocks self-packaged images in the specs (resolve SPEC-007-R013). Failure
  means custom images are not usable with that key -> document as stock-only.
- **Risk:** brick risk is low (a rejected image leaves the old app), but a power
  loss during the bootloader's in-place apply, or a validly-packaged but broken
  build, needs the wired path to recover - hence the UART requirement.

---

## T2 - UART TX/RX + boot-mode pads and the boot log

- **Priority:** high (prerequisite for T1b recovery and for any wired flash/backup).
- **Answers / closes:** the "UART/boot-log pads not identified" open point;
  enables [17-debug-and-flashing.md](17-debug-and-flashing.md) and
  [12-memory-and-flash.md](12-memory-and-flash.md) (partition sizes from the boot
  log).
- **Group:** B (teardown).
- **Equipment:** 3.3 V USB-UART adapter, multimeter, fine probes, the board
  ([10-board.md](10-board.md) shows the unlabelled test pads).
- **Procedure:**
  1. With the camera off, identify candidate pads near the SoC; find GND by
     continuity to the battery negative / USB shield.
  2. Power on and scope/probe the pads for a TX burst at reset; try common rates
     (first 115200, then 921600 and 2000000 baud) on a 3.3 V UART until the boot
     log is legible.
  3. Record the boot banner, partition/flash messages and any update/CRC lines.
     Do **not** paste any vendor strings verbatim into the repo - record only the
     derived facts (flash size, partition sizes/offsets, baud rate, pad map) as
     plain hardware facts.
- **Expected:** a readable boot log identifying the UART pads and baud, flash
  chip size and the partition table.
- **Interpretation:** fills the flash/partition `TBD-hardware` items in
  [12-memory-and-flash.md](12-memory-and-flash.md) and gives a recovery console
  for T1b.
- **Risk:** low-moderate (teardown; wrong-voltage UART could damage a pad - use
  3.3 V, never 5 V).

---

## T3 - Record time-slot schedule bit layout

- **Priority:** high value, low effort.
- **Answers / closes:** SPEC-006 (RecSchData, 0x1c..0x6f) per-slot meaning; the
  "record time-slot schedule bit layout" open point.
- **Background:** [../protocol/61-control-classes/class-0x0f-sdcard.md](../protocol/61-control-classes/class-0x0f-sdcard.md).
- **Group:** A (LAN only, write-config).
- **Equipment:** LAN host, camera password.
- **Procedure:**
  1. Read SD config (control class 0x0f sub 0); note the 7x3-word schedule block.
  2. Set `nRecMode = 2` and a **partial** schedule (e.g. record only 08:00-09:00
     on one day) via sub 1, then read sub 0 back.
  3. Compare the changed words against the chosen window to deduce the slot size
     and bit order (compare with the IR-LED schedule's 96 x 15-min, LSB-first
     layout in [../protocol/61-control-classes/class-0x13-ir-led.md](../protocol/61-control-classes/class-0x13-ir-led.md)).
- **Expected:** specific bits set for the chosen window, revealing slot size
  (likely 15-min, 32 bits/word) and ordering.
- **Interpretation:** turns the all-`0xFFFFFFFF` "record everywhere" default into a
  documented bitmap; update SPEC-006 and the class-0x0f page.
- **Risk:** low (only changes a recording setting; revert by writing back the
  original).

---

## T4 - SD status sentinels, max card size, exFAT

- **Priority:** medium-high.
- **Answers / closes:** SPEC-006-R003 (sentinels), the "SD status sentinels / max
  card size / exFAT" open point.
- **Background:** [15-sdcard-hardware.md](15-sdcard-hardware.md).
- **Group:** A (SD card, one destructive sub-step).
- **Equipment:** several microSD cards (a small FAT32 card, a >32 GB card, an
  unformatted card).
- **Procedure:**
  1. Read sub 0 with **no card** (confirm `0/0` vs a `-1` sentinel).
  2. Insert an **unformatted** card; read sub 0 (look for `-2` needs-format).
  3. Issue a format (sub 4) and poll sub 0 quickly for a transient `-3`.
  4. Insert a **>32 GB** card (FAT32, then exFAT); read sub 0 - does it mount, and
     is the capacity reported correctly in MB?
- **Expected:** which field (`SDCardSize`/`SDCardFree`) carries any `-1/-2/-3`
  sentinel; the maximum card size that mounts; whether exFAT is accepted.
- **Interpretation:** confirm or drop the sentinel values in SPEC-006; set the max
  size / filesystem support in [15-sdcard-hardware.md](15-sdcard-hardware.md).
- **Risk:** low; the format step **erases** the card.

---

## T5 - NAK / retransmit under packet loss, and the I-frame request

- **Priority:** medium.
- **Answers / closes:** SPEC-004-R011 (loss behaviour, I-frame request), the
  "NAK/retransmit" and "I-frame request record" open points.
- **Background:** [../protocol/50-media.md](../protocol/50-media.md),
  [../protocol/20-transport.md](../protocol/20-transport.md).
- **Group:** A (LAN only).
- **Equipment:** LAN host able to induce loss (e.g. a traffic-shaping rule that
  drops a percentage of inbound UDP), capture tooling.
- **Procedure:**
  1. Stream live; drop a controlled percentage of inbound A/V datagrams.
  2. Observe whether the camera retransmits the un-ACKed fragments, throttles, or
     drops frames; record the timing between a missing-fragment NAK and the
     retransmit.
  3. For an H.264 variant, send the fixed I-frame-request control record and
     capture the exact 28-byte layout and the camera's response.
- **Expected:** a measurable retransmit/throttle policy under loss; the I-frame
  request layout (for H.264 units).
- **Interpretation:** fill SPEC-004 pacing/recovery and the I-frame request
  (currently `TBD-hardware`).
- **Risk:** none.

---

## T6 - Sleep / wake thresholds on a WAN-blocked LAN

- **Priority:** medium.
- **Answers / closes:** SPEC-008-R010 (sleep thresholds, wake path), the
  "sleep thresholds and wake path" open point.
- **Background:** [../protocol/90-state-and-records.md](../protocol/90-state-and-records.md).
- **Group:** A (LAN only; needs the router to block WAN).
- **Equipment:** LAN host, router able to block the camera's WAN.
- **Procedure:**
  1. With WAN blocked and sleep **enabled**, leave the camera idle; measure how
     long until it stops answering discovery/connect, and whether ping stays up at
     elevated latency.
  2. Wake it (button press) and confirm it answers again; measure the wake time.
  3. Repeat with sleep **disabled** and confirm it stays reachable and
     port-stable.
- **Expected:** the idle-to-sleep threshold, the wake path that works with WAN
  blocked, and confirmation that disabling sleep keeps it reachable.
- **Interpretation:** quantify SPEC-008 sleep timers.
- **Risk:** none.

---

## T7 - Online self-download trigger (class 0x1a sub 3) on this build

- **Priority:** medium.
- **Answers / closes:** SPEC-007-R009, the "online self-download trigger" open
  point.
- **Background:** [../protocol/61-control-classes/class-0x1a-update.md](../protocol/61-control-classes/class-0x1a-update.md),
  [../protocol/80-firmware-update-online.md](../protocol/80-firmware-update-online.md).
- **Group:** A (LAN only; a small HTTP server on the LAN).
- **Equipment:** LAN host running a plain HTTP/1.1 server that serves a valid
  packaged image with a correct `Content-Length`.
- **Procedure:**
  1. Stand up the HTTP server on the LAN serving the **stock** packaged image at a
     known URL.
  2. Send control class 0x1a sub 3 with opcode 0x01 and that URL at offset 4
     (see [../../specs/vectors/ota-trigger-start.hex](../../specs/vectors/ota-trigger-start.hex)).
  3. Observe whether the camera issues the HTTP GET (server access log) and then
     stages/reboots, or whether it only ACKs and does nothing.
- **Expected:** either a fetch+apply (the trigger is implemented on this build) or
  an ACK with no fetch (not implemented, matching the current documentation).
- **Interpretation:** set SPEC-007-R009 for this build; if other builds differ,
  record per build.
- **Risk:** low if the served image is the stock image (no key risk); treat a
  custom served image as Group C (same caveat as T1b).

---

## T8 - Factory-reset scope

- **Priority:** medium-low.
- **Answers / closes:** SPEC-008-R005 (reset scope), the "factory-reset scope"
  open point.
- **Background:** [../protocol/90-state-and-records.md](../protocol/90-state-and-records.md),
  [17-debug-and-flashing.md](17-debug-and-flashing.md).
- **Group:** A (LAN only; destructive to settings).
- **Equipment:** LAN host.
- **Procedure:**
  1. Record the pre-reset state: camera password, stored Wi-Fi, the server-id
     fields in the search reply, UID.
  2. Perform the reset action (hold the reset key until the indicator changes).
  3. Re-provision Wi-Fi, then read discovery/connect and the info reply and
     compare: is the password back to `8888`? Are the stored server ids cleared?
     Is the UID unchanged?
- **Expected:** password returns to `8888`, UID preserved; whether the stored
  server ids and other settings are cleared.
- **Interpretation:** define the reset scope in SPEC-008.
- **Risk:** low; erases user settings (Wi-Fi/password) - re-provision afterwards.

---

## Additional lower-priority items

- **T9 - UDP-17900 request opcode** (Group A): capture a working discovery
  exchange to pin the exact request type/sub that elicits the full info reply
  (SPEC-001-R013).
- **T10 - TCP 10105 (`3TEG`) on other units** (Group A): port-probe and, if open,
  confirm the `3TEG` wrapper (SPEC-002-R013).
- **T11 - Thumbnail (class 0x0f sub 8) on other builds** (Group A): confirm
  whether any build returns a thumbnail (SPEC-006-R014).
- **T12 - Sub-stream / H.264 & Opus variants** (Group A): on a non-MJPEG unit,
  read media params and confirm the H.264/Opus profiles (SPEC-004).
- **T13 - Chunked session-push driven end-to-end** (Group A/C): confirm whether
  any client drives the 0xda95 channel (SPEC-007-R010); treat a custom image as
  Group C.
- **T14 - Download resume semantics** (Group A): confirm the sub-6 `position`
  argument / offset resume rules over a full file (SPEC-006-R011).

---

## Feeding results back into the specs

Each completed test should be turned into a spec update via the clean-room
question loop: file a question in [`../../questions/`](../../questions/) (from
`questions/TEMPLATE.md`) stating which spec requirement the measurement resolves,
then update the affected `docs/` and `specs/` pages (removing the `TBD-hardware`
marker and the matching line in
[../protocol/99-open-points.md](../protocol/99-open-points.md)), and record the
dated observation in [20-hardware-test-results.md](20-hardware-test-results.md).
Record only derived facts (values, layouts, timings) - never vendor strings or
console output verbatim.
