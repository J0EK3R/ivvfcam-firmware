# firmware/

Independent (clean-room) firmware for the iVVFCam camera (Beken BK7256, RISC-V
rv32imac). Status after task 112: **two images build and pass every host-side check;
neither has been run on hardware yet.** The test procedure is step E of
[`../docs/hardware/22-stage1-bringup.md`](../docs/hardware/22-stage1-bringup.md).

| Image | What it does | Deliverable |
|---|---|---|
| **A "hello"** (primary) | UART banner with version + git sha, then `hb <n> up=<s>s` once per second. No Wi-Fi, no SD, no sensor, CPU1 not started, no flash writes. | go/no-go: does our code boot |
| **B "net"** (secondary) | A, plus: read `1:/wifi.txt` once, join the Wi-Fi (DHCP), answer UDP 10104 (search) and 17900 (info) with the explicit test identity `IVVTEST-<MAC>-000000`. | LAN test: `ping`, `tools/discover.py` |

## Clean-room rule

> **Implemented ONLY from `specs/` (and `docs/`), never from the original.**
> Allowed sources: this repository, the public Beken SDK and its public documentation,
> public toolchains and public standards. Forbidden: any vendor binary or derived listing,
> and any third-party client as a code source (a client may be used as a *test peer*
> only). If a spec is ambiguous or incomplete, file `questions/Q-NNNN-<slug>.md`.

See [`../CLEANROOM.md`](../CLEANROOM.md) and [`../questions/README.md`](../questions/README.md).

## Build

```
bash firmware/tools/setup-sdk.sh          # once: installs SDK + toolchain + venv OUTSIDE the repo (~3 GB)
bash firmware/build.sh all                # host tests, SDK build, packing, checks -> firmware/out/{hello,net}/
bash firmware/build.sh hello --repro      # additionally builds twice in different directories and compares raw.bin
python3 -I -m unittest discover -s firmware/tools/tests -v
make -C firmware/tests                    # C host tests, plain and with ASan/UBSan
bash tools/check-cleanroom.sh
```

`build.sh` fails (never skips) if a host test, the cleanroom check, the SDK build or
`tools/check-image.py` fails. One image takes about 1.5 to 2.5 minutes; `build.sh all --clean --repro` (four SDK builds) took about 8 minutes.

### What is pinned ([`sdk.lock`](sdk.lock))

| Item | Value |
|---|---|
| SDK | `bekencorp/bk_idk` tag `v2.0.1.19`, commit `a945e14a505ee5666424e13aac9596ad3c482a0b`, target `bk7256`, no submodules needed |
| Toolchain | public xPack `riscv-none-elf-gcc` 13.4.0-1 (GitHub release, sha256 pinned) behind a small compiler shim (`tools/shim`, `compat/`) |
| Host tools | cmake + ninja, Python venv with the SDK's script dependencies |
| Download host | the vendor's download host is blocked by its firewall; nothing in this repo contacts it |

### Deviations forced by the public toolchain (read before flashing)

The SDK names the Andes GCC 10.4.0 as its toolchain. That archive is only offered on the blocked
host, so the public xPack GCC is used. Everything below is **built and checked as far as a
tool can, but not proven on hardware**:

1. **Prebuilt SDK libraries** (Wi-Fi, RF, ...) were compiled by the Andes compiler against an
   older libc and are linked with another compiler's libc. ABI (`ilp32`, `rv32imac`) matches.
   The SDK's own toolchain-version comparison is skipped with its documented switch
   `APP_VERSION=test`. `compat/` supplies the pieces the new libc lacks (`__ctype_ptr__`
   table, `memcpy_ss`, CSR intrinsic header).
2. **`__global_pointer$ = 0`**: the Andes linker defined it implicitly. `check-image.py` finds no
   gp-relative access in all instructions the toolchain can decode (the start-up code only sets gp).
   **8181 Andes-specific instruction words (opcode 0x5b, shown as `.insn`) in the prebuilt libraries
   cannot be decoded**; they are counted, not checked, so the workaround is not proven for them (a
   problem is unlikely: such implicit-gp forms normally come from the Andes linker, not from archives).
3. **CSR numbers**: `compat/nds_intrinsic.h` carries Andes custom CSR numbers that are not
   verified. `check-image.py` finds only standard user-level CSRs in all decodable `csr*`
   instructions, so they are not used there; the same blind spot for custom opcodes applies.
4. **`-Werror` off** (newer GCC warns more than the SDK expects); no SDK source is patched.
5. SDK defaults for country, channel and power save (Q-0009) in image B.
6. Image B mounts the SD card with the SDK default SDIO pins of the BK7256. If the camera's socket uses
   other pins, those pins are driven as SDIO outputs (low risk, unknown).

## Flash write policy (SPEC-010-R002/R003)

Watchdog: the SDK starts the interrupt watchdog (8 s) and the task watchdog (16 s) and feeds both; it is not
disabled. A hung start-up therefore shows as a reset loop every 8-16 s.


The images must not write or erase any flash DATA; they do not refuse status-register writes (below). Mechanisms, all visible in `out/<image>/CHECK.txt`:

- Linker `--wrap` redirects `bk_flash_write_bytes`, `bk_flash_erase_sector`,
  `bk_flash_erase_block`, `bk_spec_flash_write_bytes`, `bk_flash_partition_write` (list:
  [`src/platform/guard_symbols.txt`](src/platform/guard_symbols.txt)) to wrappers in
  `src/platform/flash_guard.c` that refuse and print `FLASH-GUARD blocked ...`. The same file
  wraps `start_cpu1_core`, so CPU1 is never started (`CPU1-GUARD: start_cpu1_core refused`).
- The SDK key/value store (EasyFlash) is switched off (`CONFIG_EASY_FLASH=n`, checked in the build's
  `sdkconfig`), and the own partition table `app/common/partitions.csv` equals SPEC-010 section 1
  without an `easyflash` entry (`tools/check-partitions.py` compares the table the build really used).
- `check-image.py` scans the objdump code listing and the image: the real flash write/erase code is either
  not linked at all or referenced only from the guarded entry points; no data pointer to it exists.
  Observed callers of the wrappers: `save_net_info` and `sync_base_mac_record` (SDK network
  parameter storage) and `http_flash_wr`; all of them are refused, which can only matter if the SDK
  start-up waits for a successful write (watch for `FLASH-GUARD` lines, step E).
- **NOT blocked: writes of the flash chip's status register** (non-volatile protection bits and the
  quad-enable bit). The SDK flash driver does them on three paths (same in both images):
  1. driver init: `bk_flash_driver_init` sets the protection type (`unprotect last block`) and
     `bk_flash_set_line_mode` sets the quad-enable bit (`CONFIG_FLASH_QUAD_ENABLE=y`); for an unknown
     JEDEC id the SDK uses a generic table and writes the register anyway (the id is printed as `id=0x...`);
  2. the PHY adapter table of the prebuilt Wi-Fi/RF library holds `protect none` / `unprotect last block`
     entries (calibration save), so the chip can be switched to "protect none" at run time, and a power loss
     before the restore leaves it so (the data write and erase entries of that table point to the refusing
     wrappers);
  3. flash power-save suspend/resume call `bk_flash_set_line_mode`.
  Whether the reference firmware does the same is unknown (no spec in this repo says so). After a custom
  image the protection bits can differ from the stock state: the wired tool must unprotect before writing.
  `CHECK.txt` lists the callers of these paths as INFO lines.
- SD card: image B mounts drive `1:` and opens `wifi.txt` with `FA_READ`; no FatFs function that
  creates, writes or deletes is linked (checked). FatFs itself is the SDK's read-write build.

Deviations from the specs, on purpose: image B stores nothing and never recreates `wifi.txt`
(SPEC-009-R005, R007 would write); it parses the file on every boot. The `pwd:` line may be any
later line, not only the next one. Session port 10105 is reported in the search reply, but nothing
listens there yet.

## Output (`out/`, git-ignored, never committed)

```
out/<image>/
  ivvfcam-<image>-0.1.0-flash-0x011000.bin   wired image: 34-byte CRC blocks, write at physical 0x011000
  ivvfcam-<image>-0.1.0-sd.bin               SD route: RBL package, leading word 20 20 80 0c, NEUTRAL name
  ivvfcam-<image>-0.1.0-canonical.bin        RBL with leading word "RBL\0" (experiment only)
  raw.bin, app.elf, app.map                  logical image (link address 0x10000), debug files
  flash-layout.txt BUILDINFO.txt CHECK.txt SHA256SUMS buildcfg/
out/SHA256SUMS
```

The build never creates `upk/` or `upd_pk0.bin`: the stock updater applies such a file as is (no version or
signature check). `check-image.py` fails if one appears. The user renames the SD package only in runbook
step E2, after its safety checks.

`SHA256SUMS` is checked by `sha256sum -c`. The wired file is exactly the SDK's own CRC-block bytes of
the application (cut out of its `all-app` output); `make-wired.py` asserts that our own `blocks.py`
reproduces them (CRC-16, poly 0x8005, init 0xFFFF, **big endian** stored). The bootloader and the CPU1
companion image of the SDK are never part of a deliverable.

## What `check-image.py` verifies

Raw size and first word, `BK7256`/`head` markers, wired image start/CRCs/end/protected ranges, SD and
canonical packages (header fields, sizes, round trip to `raw.bin`), partition table, EasyFlash off,
flash guard evidence, no SD-writing FatFs functions, the gp and CSR assumptions above, `SHA256SUMS`.

## Safety rules (brick risk is real - no A/B slot)

1. Nothing destructive before the UART link is identified and demonstrated read-only.
2. Take a full flash backup before the first write; keep it private, never commit it.
3. Keep a verified stock reflash route and rehearse it before iterating.
4. Use a spare camera for first custom images.
5. After a custom image is on the camera, the way back to stock is **the wired path only** (our images
   have no SD updater).

## Publishing gate

Built images are **never committed** (the gate forbids tracked `*.bin`, `*.rbl`, `*.elf`). Images may be
published later **only after a licence check of the SDK's closed-source binary blobs**.

## Layout

| Path | Content |
|---|---|
| `sdk.lock` | pinned SDK, toolchain, decision log |
| `build.sh` | end-to-end build (see above) |
| `tools/` | `setup-sdk.sh`, `pack-rbl.py`, `blocks.py`, `make-wired.py`, `check-image.py`, `check-partitions.py`, `discover.py`, `shim/`, `tests/` |
| `compat/` | small replacements for the Andes-only toolchain pieces |
| `app/hello`, `app/net` | SDK project layers of the two images, `app/common/partitions.csv` |
| `src/<module>/` | one module per spec |
| `tests/` | C host tests and golden reply vectors |
| `out/` | build output, git-ignored |
| `ROADMAP.md` | staged plan 0-9 |

## Modules

Only `src/platform/` may include SDK headers. All protocol modules stay free of SDK includes so they
build and test on the host.

| Module | Spec | State |
|---|---|---|
| `src/discovery` | SPEC-001 | UDP 10104 / 17900 responders (pure C, tested) |
| `src/provision` | SPEC-009 | `wifi.txt` parser (pure C, tested) |
| `src/platform` | SPEC-010 | console, heartbeat, flash guard, SD read, Wi-Fi station, UDP sockets |
| `src/version` | - | version strings (`git describe`, no timestamp) |
| `src/transport`, `session`, `media`, `control`, `sdcard`, `update`, `config` | SPEC-002..008 | skeleton only |

## Test peer

`python3 -I firmware/tools/discover.py [--host IP]` sends the search request (UDP 10104) and the info
request (UDP 17900) and prints the parsed replies, including the check that the password field is zero
(SPEC-001-R010). Its parsers are unit-tested against golden replies in `tests/vectors/`.
