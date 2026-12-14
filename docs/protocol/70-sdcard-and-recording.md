# 70 - SD card and recording

This page covers the on-card layout, the record schedule, and the file/time
conventions. The control commands that drive the SD card are in
[61-control-classes/class-0x0f-sdcard.md](61-control-classes/class-0x0f-sdcard.md);
this page is the storage-and-recording background.

## Card volume

- The SD card is a **FAT** volume mounted as FatFs drive `1:`. The same volume
  holds the firmware-update directory (`upk/`, see
  [72-sdcard-firmware-update.md](72-sdcard-firmware-update.md)), the Wi-Fi
  provisioning file (`wifi.txt`, see
  [71-sdcard-provisioning.md](71-sdcard-provisioning.md)) and a few factory/test
  files.
- Capacity is reported in **megabytes** via the config struct (`SDCardSize` /
  `SDCardFree`, class 0x0f sub 0). No-card state observed as `0 / 0`.

## Recording

- Recording is controlled by the config struct fields `nRecMode` (0 off /
  1 alarm/event / 2 schedule), `nRecFrameW/H`, `nRecLong` (clip length in
  **minutes**), `bRecVoice`, `bRecLoop` and the 7-day record time-slot schedule.
- `nRecStatus` is 1 while recording, 0 when idle.
- With `nRecLong = 3`, the camera rolls to a new file every 3 minutes; each closed
  clip becomes an entry in the recording index DB.

## Record time-slot schedule

The config struct's 0x1c..0x6f block is a **7-day x 3-u32** weekly timetable (the
record schedule), distinct from the IR-LED schedule (class 0x13). `nRecMode = 2`
selects it. Both sampled cameras read it all-`0xFFFFFFFF` (record in every slot),
so the per-slot bit meaning could not be differentiated and is `TBD-hardware`.

## File list, naming, container, time base

- The file list (class 0x0f sub 2) enumerates the recording index DB
  (`1:/recdata.db`). Each entry has a name, start/end time and byte size.
- **Container: AVI.** File names are `YYYY-MM-DD_HH-MM-SS.avi`. The downloaded
  file begins `RIFF....AVI `; its RIFF size field is an oversized placeholder, so
  use the list `Size` for the true length.
- **Time base:** `RecStart` / `RecEnd` are `time_t` seconds that read the camera's
  **local wall clock** (no timezone applied); they match the file-name timestamp.
  `RecEnd - RecStart` equals the clip length (180 s for `nRecLong = 3`,
  confirming the minute unit).
- **Size unit:** bytes.

## Observed behaviour

See [../hardware/20-hardware-test-results.md](../hardware/20-hardware-test-results.md)
and [61-control-classes/class-0x0f-sdcard.md](61-control-classes/class-0x0f-sdcard.md)
for the dated observations (6- and 67-recording lists, playback, download, quick
format).
