# Clean-room policy (binding)

This project builds an independent firmware (and documentation) for the iVVFCam
camera. To keep the result free of any derived-code contamination, the project
is organised as a **clean room**. This document is binding for everyone who
contributes.

## Roles

- **Dirty room.** Where the original device is studied. People working there may
  read the original and write **only** prose, byte tables and test vectors in
  Markdown that describe observed facts. They never write code that implements
  the device, and their working notes never enter this repository.
- **Specification gate.** The act of turning an observation into a spec/doc
  page: restating facts (wire formats, byte values, behaviours, timings,
  constants, hardware facts) in one's own words and tables, and removing
  everything that is not a plain interoperability fact - addresses, symbol
  names, call chains, internal identifiers and any provenance markers.
- **Clean room.** This repository, and every implementation session that writes
  firmware. These sessions read **only** this repository (and public SDK/standard
  documentation). They must not consult any original binary, disassembly,
  decompilation or any third-party client "as a reference implementation to
  copy". An independent client may be used as a **test peer**, never as a code
  source.

## Firewall rule

1. No content of the repository may be copied, translated, paraphrased
   line-by-line or structurally mirrored from decompiled or disassembled
   original code. Only facts needed for interoperability (wire formats,
   constants, state behaviour, hardware facts) may enter, described
   independently of how the original code is organised.
2. The repository contains no function names, addresses, symbol names, struct
   dumps, pseudocode or control-flow descriptions derived from the original
   binaries, and no original binary or substantial extract of one.
3. Implementation sessions work from `specs/` (and `docs/`) only. If a spec is
   ambiguous or incomplete they file a question instead of consulting the
   original.
4. The dirty room never hands over code or code-shaped text. Answers are
   behaviour descriptions plus test vectors.
5. Every spec change that originates from a question is recorded in `questions/`
   so the trail shows facts, not code.
6. Public documentation must contain no analysis provenance: no mention of
   application or package analysis, reverse-engineering tooling, decompilation,
   "verified against ..." wording, vendor application names or app-internal
   identifiers. State facts plainly ("the camera responds with ...", "observed
   on the device").

## Naming

The camera is **iVVFCam** throughout the repository (documents, specifications,
file names, image names).

### The single permitted occurrence of the older vendor name

There is exactly **one** place where the older vendor name may appear: it is a
byte-for-byte **wire constant** - the HTTP `User-Agent` header value the device
sends on its online firmware-update request. Because it is transmitted on the
wire verbatim, an interoperable implementation must reproduce it exactly, so it
is documented as a labelled **wire constant** in
`docs/protocol/80-firmware-update-online.md` (and in `specs/SPEC-007-update.md`).
That `User-Agent` value is the only allowed instance; it must always carry the
"wire constant" label. Any other occurrence of the older name is a policy
violation. The clean-room check (`tools/check-cleanroom.sh`) enforces this.

## Question / answer loop

1. An implementation session finds a gap and creates
   `questions/Q-NNNN-<slug>.md` from `questions/TEMPLATE.md` (status `open`),
   stating which spec section is affected and what exact fact is missing -
   nothing else.
2. The question is handed to the dirty room.
3. The dirty room researches locally, writes the answer as behaviour + byte
   table + test vector (no code), then **first** updates the affected `docs/`
   and `specs/` page, and only then sets the question to `answered` with a link
   to that change. The answer lives in the spec; the question file is the audit
   trail only (kept short).
4. The change is reviewed against the checklist below before it is merged.
5. The implementation session re-reads the updated spec and continues. Questions
   that need real hardware are marked `needs-hardware` and become entries in
   `docs/protocol/99-open-points.md` and
   `docs/hardware/20-hardware-test-results.md`.

## Review checklist (applied to every change)

- [ ] No forbidden provenance words (application/package analysis,
      reverse-engineering tooling, decompilation, "verified against ...").
- [ ] No function names, no symbol names, no memory/code addresses, no
      pseudocode, no control-flow-from-decompile.
- [ ] The older vendor name appears nowhere except the single labelled
      `User-Agent` wire constant.
- [ ] No binary files other than own hardware photographs; photographs have EXIF
      metadata stripped (no GPS); no vendor or application imagery.
- [ ] Every new/changed spec requirement has an ID and MUST/SHOULD wording, and
      a golden vector or a test method where a wire format is involved.
- [ ] Every published number is reproducible (script or stated observation).

Run `tools/check-cleanroom.sh` locally; it must pass before committing.
