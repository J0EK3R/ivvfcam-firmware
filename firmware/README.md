# firmware/

Independent (clean-room) firmware for the iVVFCam camera (Beken BK7256, RISC-V
rv32imc). **This directory is currently an empty skeleton: headers, READMEs and
placeholder build files only. No protocol logic is implemented yet.**

## Clean-room rule

> **Implemented ONLY from `specs/` (and `docs/`), never from the original.**
> Allowed sources: this repository, public Beken SDK and toolchain documentation,
> and public standards. Forbidden: any vendor binary or its disassembly, and any
> third-party client as a code source (a client may be used as a *test peer*
> only). If a spec is ambiguous or incomplete, file `questions/Q-NNNN-<slug>.md`
> - do not look at the original.

See [`../CLEANROOM.md`](../CLEANROOM.md) and [`../questions/README.md`](../questions/README.md).

## Toolchain decision

- **SDK:** the public Beken Armino SDK, target `bk7256` (FreeRTOS, lwIP, FatFs),
  used as an **external, pinned dependency outside this repository**. Its
  coordinates live in [`sdk.lock`](sdk.lock) and are still **unverified
  placeholders** that must be confirmed from public Beken documentation.
- **Scope: incremental.** Our code replaces **only the application slot**. The
  bootloader, RF calibration, key/value store and backup UID stay untouched
  (SPEC-007-R012).
- **Packaging:** `tools/pack-rbl.py` (from SPEC-007 only) wraps the application
  into an RBL update image.
- **Debug:** UART log console captured to a file; the add-debug-output-then-observe
  loop applies. JTAG is optional and not a dependency.

## Safety rules (brick risk is real - no A/B slot)

1. Nothing destructive before the UART link is identified and demonstrated
   read-only.
2. Take a full flash backup before the first write; keep it private, never commit it.
3. Keep a verified stock reflash route and rehearse it before iterating.
4. Use a spare camera for first custom images.

## Publishing gate

Built images are **never committed** (the gate forbids tracked `*.bin`, `*.rbl`,
`*.elf`). Build output goes to the git-ignored `out/`. Images may be published
later **only after a licence check of the SDK's closed-source binary blobs**.
Until then nothing is built or released.

## Layout

| Path | Content |
|---|---|
| `sdk.lock` | pinned external SDK and toolchain coordinates (placeholders) |
| `build.sh` | documented stub: SDK build, then RBL packing |
| `tools/pack-rbl.py` | documented stub of the RBL packer (SPEC-007) |
| `src/<module>/` | one module per spec, see the table below |
| `out/` | build output, git-ignored |
| `ROADMAP.md` | staged plan 0-9 |

## Modules

Only `src/platform/` may include SDK headers. All protocol modules must stay
free of SDK includes so they build and test on the host.

| Module | Spec |
|---|---|
| `src/discovery` | SPEC-001 |
| `src/transport` | SPEC-002 |
| `src/session` | SPEC-003 |
| `src/media` | SPEC-004 |
| `src/control` | SPEC-005 |
| `src/sdcard` | SPEC-006 |
| `src/update` | SPEC-007 |
| `src/config` | SPEC-008 |
| `src/provision` | SPEC-009 |
| `src/platform` | SPEC-010 |
