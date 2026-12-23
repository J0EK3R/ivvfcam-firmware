# provision

- **Spec:** SPEC-009 (R001-R012)
- **Status:** wifi.txt parser (`wifi_txt.[ch]`) implemented and host-tested; reading the card and joining live in `platform/` (image B stores nothing)
- **Responsibility:** wifi.txt and network provisioning, AP mode

Include rule: no SDK includes allowed; only `platform/` may include SDK headers, so this module stays host-testable.

Open questions: see [`../../../questions/README.md`](../../../questions/README.md).
