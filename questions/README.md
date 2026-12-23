# Clean-room question log

When an implementation session hits a gap in the specifications, it files a
question here **instead of consulting any original binary**. The question/answer
loop is defined in [`../CLEANROOM.md`](../CLEANROOM.md).

## How to file a question

1. Copy [`TEMPLATE.md`](TEMPLATE.md) to `Q-NNNN-<slug>.md` (next free number,
   zero-padded to four digits; `<slug>` is a short kebab-case topic).
2. Fill in the question: the exact missing/ambiguous fact, which spec section is
   affected, and what you are implementing. Nothing else.
3. Set **Status: open** and commit.

The answer is written by the dirty room: it first updates the affected `docs/`
and `specs/` pages, then summarises in the question file and sets the status to
`answered` (or `needs-hardware` if real hardware is required to confirm).

## Index

| ID | Title | Status | Spec affected |
|---|---|---|---|
| [Q-0001](Q-0001-uart-pads.md) | UART pads, voltage, baud rate and boot log | partially-answered | SPEC-010 (platform), SPEC-007-R013 |
| [Q-0002](Q-0002-serial-loader-entry.md) | Wired flash/recovery entry and full flash read-back | partially-answered | SPEC-007-R013 |
| [Q-0003](Q-0003-flash-partition-table.md) | Flash chip and complete partition table | partially-answered | SPEC-010, SPEC-007-R012 |
| [Q-0004](Q-0004-app-link-requirements.md) | Application link and header requirements | answered | SPEC-007, SPEC-010 |
| [Q-0005](Q-0005-self-packaged-rbl-boot.md) | Does a self-packaged RBL boot? | needs-hardware | SPEC-007-R013 |
| [Q-0006](Q-0006-rbl-header-offsets.md) | RBL header byte-offset table and header-CRC input | answered | SPEC-007-R001, R003 |
| [Q-0007](Q-0007-sd-update-staging.md) | SD update path: naming, size limit, log line, insert timing | partially-answered | SPEC-007-R007, R008 |
| [Q-0008](Q-0008-kv-store-format.md) | Persistent key/value store keys and format | answered | SPEC-008 |
| [Q-0009](Q-0009-wifi-parameters.md) | Wi-Fi STA/AP parameters and wifi.txt syntax | partially-answered | SPEC-009 (R012), SPEC-010 |
| [Q-0010](Q-0010-platform-budget.md) | RAM/CPU budget, sockets, buffers, stack sizes | needs-hardware | SPEC-010 |
| [Q-0011](Q-0011-udp-17900-opcode.md) | UDP 17900 request opcode and 240-byte response layout | answered | SPEC-001 |
| [Q-0012](Q-0012-retransmit-keepalive.md) | NAK/retransmit and keepalive tolerances, lock-out, password form | needs-hardware | SPEC-002, SPEC-003 |
| [Q-0013](Q-0013-control-class-table.md) | Control class/sub table, unknown-class answer, schedule bits | needs-hardware | SPEC-005 (R004) |
| [Q-0014](Q-0014-factory-reset-sleep.md) | Factory-reset scope and sleep/wake thresholds | needs-hardware | SPEC-008 |
| [Q-0015](Q-0015-sensor-interface.md) | Camera sensor part, interface and init data | needs-hardware | SPEC-004, SPEC-010 |
| [Q-0016](Q-0016-jpeg-settings.md) | JPEG encoder settings, frame size, frame rate, sub-stream | needs-hardware | SPEC-004 |
| [Q-0017](Q-0017-audio-settings.md) | Audio gain, sample rate, ADPCM framing and A/V sync | needs-hardware | SPEC-004 |
| [Q-0018](Q-0018-codec-variants.md) | H.264/Opus variants: in scope or not | answered | SPEC-004 |
| [Q-0019](Q-0019-sdcard-recording.md) | SD recording container, index, naming, sentinels, limits | needs-hardware | SPEC-006 |
| [Q-0020](Q-0020-update-triggers-authenticity.md) | Online trigger, chunked push, update authenticity scheme | needs-hardware | SPEC-007 (R009, R010, R014) |
| [Q-0021](Q-0021-power-fail-apply.md) | Bootloader apply power-fail semantics | needs-hardware | SPEC-007 |
| [Q-0022](Q-0022-ap-provisioning.md) | AP-mode provisioning network parameters | answered | SPEC-009 |
| [Q-0023](Q-0023-first-image-hardware-unknowns.md) | Hardware facts the first built images depend on | needs-hardware | SPEC-010, SPEC-009 |

Statuses: `open` (awaiting answer), `answered` (resolved, spec updated),
`partially-answered` (spec updated; a stated remainder needs hardware),
`needs-hardware` (answer depends on a measurement on the real camera; also
listed in the open-points pages).
