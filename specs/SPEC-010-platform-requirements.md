# SPEC-010 - Platform requirements

What the platform must provide for a clean-room iVVFCam firmware, and the fixed
facts of the reference unit an application image must fit: flash layout, link
addresses, image format in flash, console UART and SDK generation. Sections 1-4 are
normative for stage 1 (first own image); section 6 is still a stub.

## 1. Flash layout (reference unit)

The reference unit has a **4 MiB** serial NOR flash (the layout below ends exactly
at `0x400000`). Partitions, in **physical flash addresses** (byte offsets into the
flash chip), as compiled into the reference firmware:

| # | name | physical start | size (hex) | size | end (exclusive) | format | written by |
|---|---|---|---|---|---|---|---|
| 0 | bootloader | `0x000000` | `0x011000` | 68 KiB | `0x011000` | code (CRC blocks, section 2) | factory only |
| 1 | app (CPU0 application) | `0x011000` | `0x1CB000` | 1836 KiB | `0x1DC000` | code (CRC blocks) | bootloader (update apply), wired flash |
| 3 | app1 (CPU1 application) | `0x1DC000` | `0x077000` | 476 KiB | `0x253000` | code (CRC blocks) | bootloader (update apply), wired flash |
| 2 | download (update staging, "ota") | `0x253000` | `0x187000` | 1564 KiB | `0x3DA000` | plain data | application (SD / online / push update) |
| 7 | user data (key/value store, backup identity) | `0x3DA000` | `0x024000` | 144 KiB | `0x3FE000` | plain data | application |
| 5 | RF calibration | `0x3FE000` | `0x001000` | 4 KiB | `0x3FF000` | plain data | factory / RF calibration |
| 6 | network info (MAC etc.) | `0x3FF000` | `0x001000` | 4 KiB | `0x400000` | plain data | factory |

`#` is the partition index used by the platform's partition API (index 4 is unused).
The update writer uses index 2. This layout is identical to the default 4 MiB
`bk7256` partition table of the public Beken Armino SDK (bootloader 68K, app 1836K,
app1 476K, download 1564K, usr_config 144K, rf_firmware 4K at `0x3FE000`,
net_param 4K at `0x3FF000`).

Inside the user-data partition the reference firmware keeps its key/value store
(an EasyFlash V3 environment) at physical `0x3EB000`, size `0x2000` (8 KiB), and
the backup-identity record in the 4 KiB sector at physical `0x3E9000` (a 200-byte
record that carries the ASCII marker `ESNF` at record offsets 0x00 and 0xC4). Which
other parts of the partition are in use is `TBD-hardware` (needs a flash
read-back).

- **SPEC-010-R001 (MUST).** An application image MUST use exactly this partition
  table (same start/size for all seven partitions).
- **SPEC-010-R002 (MUST NOT).** Until a full flash read-back has mapped the user-data
  partition, an iVVFCam application MUST NOT erase or write anything in
  `0x3DA000..0x3FFFFF` (user data, RF calibration, network info) and MUST NOT write
  the bootloader. Reading is allowed.
- **SPEC-010-R003 (MUST).** In particular the SDK's own key/value store MUST NOT be
  enabled at its SDK default address (`0x3FC000`, inside the reference user-data
  partition). A stage-1 image MUST perform no flash writes at all. A later own
  store needs an explicitly chosen, read-back-verified free area (decision recorded
  in SPEC-008).

## 2. Application image: link and flash format

- **CPU address map of flash code.** The CPU executes code directly from flash
  through a CRC-stripping mapping: every **34-byte** physical block holds **32**
  bytes of code/data followed by a 2-byte CRC-16. Logical (CPU) address =
  physical address x 32 / 34. Hence:

  | item | physical | logical (CPU address) |
  |---|---|---|
  | bootloader start | `0x000000` | `0x000000` |
  | CPU0 application start | `0x011000` | `0x010000` |
  | CPU1 application start | `0x1DC000` | `0x1C0000` |
  | end of CPU1 partition | `0x253000` | `0x230000` |

  Maximum logical image sizes: CPU0 `0x1B0000` (1769472) bytes, CPU1 `0x70000`
  (458752) bytes.
- **CRC-16 of the 34-byte blocks.** The physical format is the one produced by the
  public Armino SDK image tool for `bk7256` (CRC-16, polynomial `0x8005`, init
  `0xFFFF`, applied per 32-byte block). The exact stored byte order is to be
  confirmed on a flash read-back (`TBD-hardware`); a wired-flash image MUST be
  produced with the SDK tool, not by hand.

- **SPEC-010-R004 (MUST).** The CPU0 application MUST be linked to run at logical
  address `0x10000` with its first byte being the reset entry (the RISC-V startup
  code; there is no separate header or metadata block in front of the
  application). The reference image starts with RISC-V startup code at `0x10000`,
  has the ASCII SoC name `BK7256` (NUL-padded) at image offset `0x100` and the
  ASCII word `head` at image offset `0x110`; the standard bk7256 startup of the
  public SDK produces exactly this layout, and an own image SHOULD keep it
  (whether the bootloader checks these words is `TBD-hardware`).
- **SPEC-010-R005 (MUST).** If a CPU1 image is used it MUST be linked for logical
  `0x1C0000` (SDK option `CPU1 offset = 0x1c0000`). A stage-1 image SHOULD NOT start
  CPU1; the old CPU1 code may then remain in its partition untouched.
- **SPEC-010-R006 (MUST).** Images reach the app partitions in one of two forms:
  1. **Update package (SD / OTA):** the logical raw image wrapped as an RBL package
     (SPEC-007 section 1a, R020). The bootloader decrypts/decompresses it and
     writes it to the app partition(s), producing the CRC-block format itself.
  2. **Wired flash:** a physical CRC-block image written at physical `0x011000`
     (and, if present, `0x1DC000`). The SDK's combined `all-app` output starts with
     the SDK bootloader at physical 0; for this camera the bootloader region MUST
     be skipped (write from `0x011000` only, R002) so the reference bootloader
     stays in place.

## 3. Console UART

- **SPEC-010-R007 (SHOULD).** The log console SHOULD be the SDK default for
  `bk7256`: the SoC's UART1 (pins GPIO10 = RX, GPIO11 = TX, 3.3 V logic),
  **115200 baud, 8N1**, no flow control. On BK7256 the log of both CPUs and the
  console command line are on UART1, and the same UART1 is the port of the public
  Beken serial flash tool (`BKFIL`). Which board pads carry these pins and the boot log of the
  reference firmware are `TBD-hardware` (Q-0001).
- The reference firmware contains the SDK start-up log lines
  `ARMINO Version: v1.5.0`, `armino rev: ...`, `armino soc id: ...` and the flash
  driver line `id=0x<jedec>` (tag `flash`); on first UART contact they identify the
  console port, and the last one the flash chip.

## 4. SDK generation of the reference firmware

| item | value |
|---|---|
| SDK | Beken Armino, version string `v1.5.0` (internal "armino_main" line, SDK libraries built `Mar 19 2023`) |
| SoC configuration | `bk7256`, dual RISC-V CPU0 + CPU1 (both images present in the reference package) |
| Application build date | `Aug 14 2024` |
| RTOS / stacks | FreeRTOS, lwIP, FatFs (SD = drive `1:`), EasyFlash V3 key/value, BLE |
| Toolchain of that SDK line | Andes `nds32le-elf-mculib-v5` RISC-V GCC, prefix `riscv32-elf-` |
| Update format | RT-Thread-style RBL, AES-256-CBC + gzip, default packager key |

- **SPEC-010-R008 (SHOULD).** An own image SHOULD be built with a public Armino SDK
  release that still supports the `bk7256` target. The last public tag with
  `middleware/soc/bk7256` and `middleware/boards/bk7256` is `bk_idk` **v2.0.1.19**
  (commit `a945e14a505ee5666424e13aac9596ad3c482a0b`); `bk_avdk` v2.0.1.19 pins
  exactly that `bk_idk` commit as its submodule. Later 2.x tags dropped `bk7256`.
  That release names `riscv32-elf-gcc` 10.4.0 (Andes build
  `2023-05-08_nds32le-elf-mculib-v5`, default path
  `/opt/risc-v/nds32le-elf-mculib-v5`) as its `bk7256` toolchain. Its board-default
  partition table equals section 1; note that its `projects/app` variant splits
  the user-data range into `usr_config` 136K + `easyflash` 8K at `0x3FC000` - that
  split MUST NOT be used to write flash (R002/R003). The SDK's bootloader binary
  MUST NOT be flashed (R002).

## 5. Platform services (known inputs, non-normative)

- **SoC:** Beken BK7256 (RISC-V); platform provides an RTOS, a TCP/IP stack, FatFs,
  a BLE stack and a key/value flash store (see
  [../docs/hardware/11-soc-bk7256.md](../docs/hardware/11-soc-bk7256.md)).
- **Network sockets:** at least UDP 10104 (search), UDP 17900 (info), one dynamic
  UDP session port, the chunked-push channel, and optionally TCP 10105.
- **Timers:** heartbeat (2 s while streaming), receive timeout (~22 s at keepalive
  30), live-refresh (~6 s), ACK pacing (~40 ms) - see SPEC-003 / SPEC-002.
- **Media:** JPEG/MJPEG encode at 640x480 ~20 fps (~2.3 Mbit/s observed) and
  8 kHz IMA-ADPCM audio. No H.264 or Opus path exists on the BK7256 reference
  firmware (SPEC-004).
- **Storage:** FatFs SD volume for recordings (`.avi`), the `upk/` update
  directory, `wifi.txt`, and factory/test files; partitions per section 1.

## 6. To be determined (`TBD-hardware` / later task)

- Concrete RAM and CPU budget; socket count and buffer sizes under peak load.
- Flash chip vendor/JEDEC id (read it from the boot log line in section 3).
- Board pads of UART1 (Q-0001); CRC-16 byte order in a flash read-back.
- Sensor/ISP interface specifics.
