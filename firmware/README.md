# firmware/

This directory will hold the independent (clean-room) firmware source for the
iVVFCam camera. **It is intentionally empty for now.**

## Status

No firmware source has been written yet. The current phase of the project is
documentation and specification (see the repository `README.md`). Writing the
firmware is a separate, later task that starts only once the specifications in
`specs/` are reviewed as sufficient for an independent re-implementation.

## Toolchain

The programming language, RTOS/SDK and build system are **not decided here**.
The target system-on-chip is a Beken BK7256 (RISC-V); platform requirements
derived from observed behaviour will be collected in
`specs/SPEC-010-platform-requirements.md`. The toolchain choice is its own task.

## Clean-room rule

Any work in this directory is **clean-room implementation work**. It may use
only this repository (`specs/` and `docs/`) and public SDK/standard
documentation as sources. It must not consult any vendor binary or its analysis,
or any third-party client, as a code source. See
[`../CLEANROOM.md`](../CLEANROOM.md).
