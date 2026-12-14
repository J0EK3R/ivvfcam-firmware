# Specifications

These are the **normative** specifications for an iVVFCam-compatible firmware (or
client). Where `docs/` explains and gives background, `specs/` states what an
implementation **MUST** / **SHOULD** do, with numbered requirements, byte tables,
state machines, timers and golden vectors. Specs are written to be sufficient on
their own; they reference `docs/` only for background.

## Normative language

The key words **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT** and **MAY** are
used as in RFC 2119/8174. "The device" is the firmware being specified; "the peer"
is the client (app, bridge, or test peer) talking to it.

## Requirement IDs

Each requirement has a stable ID of the form `SPEC-00X-RNNN` (e.g.
`SPEC-002-R017`). IDs are unique across the whole set and are not reused; a
withdrawn requirement is marked withdrawn rather than renumbered.

## Conventions

- Byte order is little-endian unless a field is marked **BE**. Offsets are
  absolute within the record unless a different base ("payload offset", "data
  offset") is given.
- Byte tables use the columns: offset, size, type, value/range, meaning.
- A fact that cannot be fixed without a measurement on real hardware is marked
  **`TBD-hardware`** and cross-listed in `../docs/protocol/99-open-points.md`.

## Documents

| Spec | Title |
|---|---|
| [SPEC-001-discovery.md](SPEC-001-discovery.md) | Discovery (UDP 10104 search, UDP 17900 info) |
| [SPEC-002-transport.md](SPEC-002-transport.md) | Session record layer + reliability |
| [SPEC-003-session.md](SPEC-003-session.md) | Connect / auth / keepalive / teardown |
| [SPEC-004-media.md](SPEC-004-media.md) | A/V packet formats, assembly, pacing |
| [SPEC-005-control.md](SPEC-005-control.md) | Control dispatcher + class/sub table |
| [SPEC-006-sdcard.md](SPEC-006-sdcard.md) | SD card: status, record, list, playback, format |
| [SPEC-007-update.md](SPEC-007-update.md) | Update trigger, image format, validation, recovery |
| [SPEC-008-config-and-state.md](SPEC-008-config-and-state.md) | Persistent records + power/sleep state |
| [SPEC-009-provisioning.md](SPEC-009-provisioning.md) | Wi-Fi provisioning (SD file + network) |
| [SPEC-010-platform-requirements.md](SPEC-010-platform-requirements.md) | Platform requirements (planned, later phase) |
| [conformance.md](conformance.md) | Testable requirement list + methods |
| [vectors/](vectors/) | Golden test vectors |

## Status

Phase 1: SPEC-001..009 are populated from current knowledge; unknown items are
explicit `TBD-hardware` markers. SPEC-010 is a stub for a later phase. The specs
are not yet reviewed as "sufficient to implement"; that review gates the start of
`firmware/`.
