# 15 - SD card hardware

The camera has a microSD ("TF") slot for recordings (board silkscreen "MICRO").

## Interface and format

- The card is mounted as a **FAT** volume (FatFs drive `1:`).
- Capacity is reported to clients in **megabytes** via the SD config struct
  (`SDCardSize` / `SDCardFree`, control class 0x0f sub 0).

## Observed behaviour

**Observed (2026-12-09):**
- A ~32 GB card reported `SDCardSize = 30434`, `SDCardFree = 29315` (MB), i.e.
  ~29.7 GB / ~28.6 GB.
- With **no card**, the config read `SDCardSize = 0, SDCardFree = 0` (not the
  signed `-1/-2/-3` sentinel) on one unit.
- A **quick format** (class 0x0f sub 4) completed in under ~2 s; free space jumped
  back to the full capacity; no reboot and no session drop; recording resumed.
- Recording container is **AVI**; clips roll over per `nRecLong` (minutes).

## Supported cards / limits (`TBD-hardware`)

- Maximum supported card size and whether exFAT (>32 GB) cards are accepted is not
  confirmed (the observed card was ~32 GB FAT).
- Whether the `-1/-2/-3` status sentinels appear for a no-card / unformatted /
  formatting state (vs. the observed `0/0`) is unconfirmed.

See [../protocol/61-control-classes/class-0x0f-sdcard.md](../protocol/61-control-classes/class-0x0f-sdcard.md)
for the full command set and
[../protocol/70-sdcard-and-recording.md](../protocol/70-sdcard-and-recording.md)
for the recording/file conventions.
