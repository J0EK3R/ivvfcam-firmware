# Contributing

Thank you for your interest in iVVFCam-Firmware. This is a **clean-room**
project; the rules in [`CLEANROOM.md`](CLEANROOM.md) are binding and take
precedence over anything written here. Please read that document first.

## The short version

1. **Never** add function names, memory addresses, symbol names, struct dumps,
   pseudocode, control-flow descriptions or any text derived from a vendor
   binary, disassembly or decompilation. The repository contains **facts**
   (wire formats, byte values, behaviours, timings, hardware facts) described
   independently of how any original code is organised.
2. **Never** mention vendor-app analysis, reverse-engineering tooling, package
   extraction, "verified against the app", vendor application names or
   app-internal identifiers - in docs, specs, file names, image names or commit
   messages. State facts plainly and without provenance.
3. The camera is called **iVVFCam** everywhere. The only permitted occurrence of
   the older vendor name is the single HTTP `User-Agent` wire constant, which is
   explicitly labelled as a wire constant (see `CLEANROOM.md`).
4. Add **only your own images** (hardware photographs you took yourself), with
   EXIF metadata stripped. No vendor or application imagery.
5. Every number you add must be **reproducible**: compute it with a small script
   or state the observation it comes from, never guess.

## How to propose a change

- **Documentation / specification changes:** edit the relevant `docs/` and
  `specs/` pages. Keep `docs/` explanatory and `specs/` normative (numbered
  requirements, MUST/SHOULD). Add or update a golden vector in `specs/vectors/`
  when you touch a wire format.
- **Found a gap while implementing?** Do not go looking in any vendor binary.
  File a question: copy `questions/TEMPLATE.md` to
  `questions/Q-NNNN-<slug>.md`, state exactly which spec section is affected and
  what fact is missing, and set its status to `open`. The question/answer loop
  is described in `CLEANROOM.md`.
- **Unknown or hardware-dependent facts** are marked `TBD-hardware` in the specs
  and listed in `docs/protocol/99-open-points.md` and
  `docs/hardware/20-hardware-test-results.md`.

## Style

- English, Markdown, GitHub-rendered (no build system required).
- Byte tables state **byte order** (little-endian unless marked otherwise) and
  **offset numbering** explicitly, with columns: offset, size, type,
  value/range, meaning.
- Requirement IDs are unique and stable (e.g. `SPEC-002-R017`).
- Run `tools/check-cleanroom.sh` before committing; it must pass.

## License of contributions

By contributing you agree that your documentation/specification contributions
are licensed under **CC BY 4.0** and any source-code contributions under
**Apache-2.0**, as described in [`LICENSE`](LICENSE).
