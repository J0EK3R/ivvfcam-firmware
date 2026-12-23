# discovery

- **Spec:** SPEC-001 (R001-R013)
- **Status:** UDP 10104 / 17900 responders implemented as pure functions (`discovery.[ch]`), host-tested; sockets live in `platform/`
- **Responsibility:** UDP discovery responders: search request and device-info reply

Include rule: no SDK includes allowed; only `platform/` may include SDK headers, so this module stays host-testable.

Open questions: see [`../../../questions/README.md`](../../../questions/README.md).
