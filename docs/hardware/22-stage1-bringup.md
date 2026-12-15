# 22 - Stage-1 bring-up and safety runbook

This is the hands-on companion to the plan in
[21-hardware-test-plan.md](21-hardware-test-plan.md). It is an **ordered,
safety-first procedure** to bring up a real iVVFCam on the bench far enough to:

- get a wired console (tests **T2**),
- take a full, private flash backup and map the flash layout,
- prove the stock SD re-flash loop (**T1a**), and
- only then attempt a first self-packaged image (**T1b**).

Running it closes or feeds the following open questions:

| Step | Open question it feeds |
|---|---|
| A - UART pads + boot log | [Q-0001](../../questions/Q-0001-uart-pads.md) |
| B - serial loader + flash read-back | [Q-0002](../../questions/Q-0002-serial-loader-entry.md), [Q-0003](../../questions/Q-0003-flash-partition-table.md) |
| C - rehearsed stock SD re-flash | (proves the apply loop; precondition for Q-0005) |
| D - first custom boot | [Q-0005](../../questions/Q-0005-self-packaged-rbl-boot.md) |

Do the steps **in order**. Each step is a gate: do not start the next until the
current one has succeeded.

---

## 0. Scope and safety preamble (read first)

- **Use the spare camera.** Do all of this on the spare unit, never on a camera
  you need working.
- **There is no A/B application slot.** A bad application image, or a power loss
  during the bootloader's in-place apply, cannot roll back by itself - the only
  recovery is the wired path. See
  [17-debug-and-flashing.md](17-debug-and-flashing.md).
- **Therefore the hard rule: never write flash until wired read *and* write both
  work.** Prove you can read the flash back and (via the serial loader) write it
  back *before* you let any new image touch the device.
- **Take a FULL stock flash backup first, and keep it private.** This backup is
  your only guaranteed recovery image. It is personal/vendor firmware - it must
  **never** be committed to this repository. Flash images (`*.bin`, `*.img`,
  `*.rbl`, `*.fls`) and the working folders `out/` and `backups/` are listed in
  [`.gitignore`](../../.gitignore); keep the backup there (or anywhere outside the
  repo) and do not force-add it.
- **Keep the stock SD re-flash image ready as a fallback.** The documented SD
  `upk/` path (step C) can re-apply the unmodified stock image without any wired
  tooling; have that card prepared before you start step D.
- **Electrical safety:** the SoC I/O is **3.3 V logic**. Use a 3.3 V USB-UART
  adapter only - never a 5 V adapter on the pads. Share a common ground. Do not
  back-power the board from the adapter; power the camera from its own USB/battery.

Equipment for this runbook: the spare camera, a 3.3 V USB-UART adapter, a
multimeter (continuity + DC volts), fine probes/jumper wires, a host PC (Linux or
Windows) with a serial terminal and a capture folder, and at least one FAT32
microSD card.

---

## Step A - Open the housing and identify the UART pads (Q-0001)

Goal: find the debug-console TX / RX / GND pads, their baud rate and framing, and
capture a boot log. Group B (teardown), low-moderate risk.

1. **Open the housing** and expose the main PCB. Use the board photos and the
   component map in [10-board.md](10-board.md) and
   [img/](img/) to orient yourself (SoC below the lens; several unlabelled test
   pads near the SoC).
2. **Find GND** with the multimeter in continuity mode: probe each candidate pad
   against the battery negative terminal / the micro-USB connector shield. The pad
   that beeps is ground.
3. **Find the TX candidate.** Power the camera on and watch the remaining
   candidate pads at reset:
   - With a scope: the SoC TX pad shows a burst of activity for the first moment
     after power-on (the boot log). It idles high (near 3.3 V) between bursts.
   - Without a scope: with the UART adapter's RX on a candidate pad and GND
     common, try to capture the boot chatter (next sub-step). The pad that yields
     legible text at some baud is TX; RX is then the adjacent data pad.
4. **Try baud rates.** Beken parts commonly boot-log at one of a small set of
   rates; try them in order until the log is legible, 8N1, no flow control:
   **115200**, then **921600**, then **2000000**. (The exact value on this board
   is **TO-BE-CONFIRMED** - record whichever one produces clean text; this is
   part of Q-0001.)
5. **Capture the boot log** to a file in your local `out/` folder (e.g.
   `out/bootlog-stock.txt`). Let the camera reach its normal running state.
6. **Confirm RX works** (needed for the serial loader in step B): once you suspect
   the pad pair, verify the console echoes or responds to input if the running
   firmware offers any console; otherwise RX is validated implicitly when the
   serial loader in step B handshakes.

**Record (and only record) the derived facts**, never vendor strings verbatim:
the TX/RX/GND pad locations (relative to the photos), the working **baud rate**,
framing, and the flash-size / partition lines the boot log prints. Put those into:

- [20-hardware-test-results.md](20-hardware-test-results.md): replace the
  "UART/boot-log pads not identified" open item with the dated pad map + baud.
- [10-board.md](10-board.md): update the "Test pads" row and the first "Open
  items" bullet.
- [17-debug-and-flashing.md](17-debug-and-flashing.md): fill the wired-route /
  boot-mode pad notes.
- Answer [Q-0001](../../questions/Q-0001-uart-pads.md) via the question loop.

**Gate:** do not proceed to step B until you have a legible console on known pads
at a known baud.

---

## Step B - Serial-loader entry and a FULL flash backup (Q-0002, Q-0003)

Goal: enter the SoC's serial download mode, read back the **entire** flash to a
private local file, and derive the flash size and partition table from it. Group B,
moderate risk. **This is the step that makes custom flashing recoverable.**

> Tooling note: the exact host tool, its version and the loader handshake for this
> RISC-V Beken part are **TO-BE-CONFIRMED** (this is exactly what
> [Q-0002](../../questions/Q-0002-serial-loader-entry.md) tracks). The steps below
> are the best-known general approach for a BK7256-class part; do **not** treat any
> specific tool name/version/command as verified until you have run it against this
> board and recorded the result. Do not invent version numbers.

1. **Enter the serial loader.** On Beken parts the SoC listens for a loader
   handshake on the UART very early in boot; the usual entry is: start the host
   loader tool so it is already sending the handshake, then power-cycle (or reset)
   the camera so the ROM/loader sees the handshake in its boot window. Some boards
   additionally need a boot-strap pad held/pulled at reset - the exact entry
   (button vs. pad short vs. pure reset timing) is **TO-BE-CONFIRMED** for this
   board (Q-0002). Use the same TX/RX/GND pads and baud from step A.
2. **Read back the entire flash** to a local file, e.g.
   `out/flash-stock-full.bin` (gitignored - keep it **private**). Read the full
   chip, start to end, not just a region. Verify the read: re-read and compare, or
   check the tool's reported CRC, so you know the backup is complete and good.
3. **Prove you can write, harmlessly.** Before trusting the wired write path for
   recovery, write the just-read backup **back** to the device unchanged (an
   identity restore) and confirm the camera still boots normally (watch the step-A
   console). Only once a wired read *and* a wired identity-restore both succeed is
   the wired recovery path proven. **Do not skip this** - it is the safety net for
   step D.
4. **Derive the flash layout from the backup** (offline, from your private
   `out/flash-stock-full.bin`, cross-checked against the step-A boot-log partition
   lines):
   - **Flash chip size** and sector size (and, if the tool reports it, the flash
     JEDEC/vendor id).
   - The **partition table**: the offset and size of each region - bootloader,
     application, update/staging, the key/value (settings) area, the backup UID
     region, and the RF-calibration region.

Record only the derived numbers (sizes/offsets), never dumped contents, into:

- [12-memory-and-flash.md](12-memory-and-flash.md): the flash size and partition
  table.
- [20-hardware-test-results.md](20-hardware-test-results.md): a dated line.
- Answer [Q-0002](../../questions/Q-0002-serial-loader-entry.md) (loader entry +
  read-back) and [Q-0003](../../questions/Q-0003-flash-partition-table.md) (chip +
  partition table) via the question loop.

**Gate:** do not proceed to any image write (steps C/D) until (a) the full backup
exists and is verified, and (b) the wired identity-restore has succeeded.

---

## Step C - Rehearsed STOCK re-flash via SD (T1a, zero key risk)

Goal: prove the full flash-and-reboot loop end to end using the **unmodified
stock image** - no custom keys, no custom body - before any custom image. Group A
(no wired write), no key risk. This is test **T1a**.

1. On a FAT32 card, create `upk/` and copy the **stock** packaged update image as
   `upk/upd_pk0.bin` (lowercase `.bin`; the on-device rules are in
   [../protocol/72-sdcard-firmware-update.md](../protocol/72-sdcard-firmware-update.md)).
2. Ensure there is **no** `upk/UpdateLog.txt` on the card.
3. Insert the card, watch the step-A console, and power the camera on.
4. **Expected:** the camera validates the package signature, streams it to the
   update partition, reboots once, and comes back on the **same** version;
   `upk/UpdateLog.txt` now lists the applied path, and a second boot with the same
   card does **not** re-flash (flash-once dedup).

**Interpretation:** this confirms the whole SD apply + bootloader-validate +
reboot loop on this exact unit. **If the camera does not come back even with the
stock image, STOP** - our understanding of the apply path is wrong and step D must
not be attempted. Re-flash the stock backup over the wired path if needed.

**Gate:** step D only after T1a has succeeded on this unit and the console is
attached.

---

## Step D - First custom boot (Q-0005, T1b)

Goal: answer the single biggest unknown - **does a self-packaged RBL image, built
with the public default packager key, actually boot?** Group C (brick risk);
requires steps A-C done, the wired recovery proven, and explicit go-ahead. This is
test **T1b**.

1. Take the **same** stock firmware body and change only a **1-2 character visible
   model marker** - a data-only edit, nothing in the executable. See the on-wire
   model-string slot in
   [../protocol/11-uid-and-identity.md](../protocol/11-uid-and-identity.md).
2. Repack it with the **published packager key/IV** and the documented RBL header
   fields - see [../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md)
   and the golden vector [../../specs/vectors/ota-image.md](../../specs/vectors/ota-image.md).
3. Copy it as `upk/upd_pk0.bin`, delete `upk/UpdateLog.txt`, insert the card, watch
   the console, and boot.
4. **Go / no-go - what to observe on the console and LAN:**
   - **Go (success):** the camera reboots, the bootloader validates the image,
     the application comes up, and the UDP-17900 info reply shows the **new
     marker** in the model field. That the device returns at all means the
     bootloader accepted the default-key image.
   - **No-go (rejected):** the device does not come back / sits in the bootloader /
     gives no info reply. Because the staged image only ever occupied the update
     partition, the previous application should still be intact and the camera
     should boot stock on the next cycle; if it does not, go to **Recovery**.

**Interpretation:** success confirms the public default key is the device key and
unlocks self-packaged images in the specs (resolve SPEC-007-R013, close
[Q-0005](../../questions/Q-0005-self-packaged-rbl-boot.md)). Failure means custom
images are not usable with that key on this build - document as stock-only. Record
which RBL header field values the bootloader required (name, version ordering,
serial) while answering Q-0005.

---

## Recovery (if it bricks)

1. **Try a clean power cycle first** - a rejected image usually leaves the old
   application, so the camera often boots stock on its own.
2. **Try the stock SD fallback** (step C card) - re-apply the stock
   `upk/upd_pk0.bin`.
3. **If it does not boot at all, use the wired path:** enter the serial loader
   (step B) and **write back your private `out/flash-stock-full.bin`** to restore
   the device to its exact pre-bring-up state. This is why the full backup (step B)
   and the proven identity-restore are mandatory before step D.

---

## Results-capture checklist

Tick each observation and map it back to the open question it closes. Record only
derived facts (pad map, baud, sizes, offsets, marker result) - never vendor
strings or raw console/flash contents.

- [ ] **A1** TX / RX / GND pad locations identified -> Q-0001
- [ ] **A2** Working baud rate + framing recorded -> Q-0001
- [ ] **A3** Boot log captured locally; flash-size / partition lines noted -> Q-0001 (and feeds Q-0003)
- [ ] **B1** Serial-loader entry method confirmed -> Q-0002
- [ ] **B2** Full flash read back and verified (private, not committed) -> Q-0002
- [ ] **B3** Wired identity-restore succeeded (write path proven) -> Q-0002
- [ ] **B4** Flash size + partition table derived -> Q-0003
- [ ] **C1** Stock SD re-flash applied, rebooted, came back same version -> precondition for Q-0005
- [ ] **C2** Flash-once dedup confirmed (second boot does not re-flash) -> precondition for Q-0005
- [ ] **D1** Self-packaged (default-key) marked image booted? go / no-go -> Q-0005
- [ ] **D2** Required RBL header field values recorded -> Q-0005

## Feeding results back into the specs

Each confirmed fact flows into the specs via the clean-room question loop: fill in
the matching `../../questions/Q-000x-*.md` answer, then update the affected
`docs/` and `specs/` pages (removing the `TBD-hardware` marker and the matching
line in [../protocol/99-open-points.md](../protocol/99-open-points.md)), and record
the dated observation in [20-hardware-test-results.md](20-hardware-test-results.md).
