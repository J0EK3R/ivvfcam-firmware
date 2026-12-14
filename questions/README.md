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
| _(none yet)_ | | | |

Statuses: `open` (awaiting answer), `answered` (resolved, spec updated),
`needs-hardware` (answer depends on a measurement on the real camera; also
listed in the open-points pages).
