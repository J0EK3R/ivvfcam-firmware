# Conformance

Testable requirements and how to check them. A future firmware CI (and an
independent client) can use this list; "test peer" means a client driving the
device on the LAN. Vectors are in [vectors/](vectors/).

| Requirement | Test method |
|---|---|
| SPEC-001-R002/R003 | Send [vectors/search-request.hex](vectors/search-request.hex) to UDP 10104; expect a `1TEG` 0x000c reply with one item. |
| SPEC-001-R005 | Parse the reply; the session UDP port at item +0x12 is big-endian and matches the port the connect must use. |
| SPEC-001-R010 (hardened) | Elicit the UDP-17900 info response; assert the password field (payload 0xda) is zero/absent. |
| SPEC-002-R004..R008 | Request a file list large enough to span fragments; assert reassembly uses `dgtotal`, collects all fragment indices, and decodes the full `FileCnt` (not just 9). |
| SPEC-002-R009 | Assert the peer ACKs every type-3 frame ([vectors/ack-frame.hex](vectors/ack-frame.hex)); assert re-sends stop after ACK. |
| SPEC-003-R004/R005 | Connect with plain and with hashed `8888` ([vectors/password-hash.md](vectors/password-hash.md)); both yield result 0. Wrong password yields result 3. |
| SPEC-003-R006 | Open 8 sessions; the 9th yields result 2. |
| SPEC-003-R010/R011 | Stop heartbeating; the session closes after ~T_rx. Heartbeat keeps it open. |
| SPEC-004-R004/R005 | Reassemble a video frame; strip fragment-0 header and the 5-byte trailer; the MJPEG decodes to the declared resolution. |
| SPEC-004-R008 | The media-parameters response declares codec/resolution matching the stream. |
| SPEC-005-R001/R004 | Send a control record with a wrong length field (rejected) and an unknown class/sub (accepted, no side effect). |
| SPEC-005-R006 | Send [vectors/reboot.hex](vectors/reboot.hex) twice; the device reboots and the session port changes. |
| SPEC-006-R001/R002 | Read sub 0 (120 bytes, capacities in MB); set a field via sub 1; read back the change. |
| SPEC-006-R004..R008 | List a card with >9 recordings; assert the decoded entry count equals the header `FileCnt`. |
| SPEC-006-R011/R012 | Download a file in chunks to the list `Size`; assert completion uses the list size, not the RIFF header. |
| SPEC-006-R013 | Format (sub 4, twice); poll sub 0; free space returns to full within a few seconds, no reboot. |
| SPEC-005-R007 (0x13) | Set an IR-LED schedule and read it back; decode per [vectors/ir-led-schedule.md](vectors/ir-led-schedule.md) and assert the on/off times round-trip. |
| SPEC-007-R011 | Build the update query from the model string; assert `CurrVer` matches [vectors/version-code.md](vectors/version-code.md) for the reported version. |
| SPEC-007-R004 | Encrypt the plaintext block from [vectors/ota-image.md](vectors/ota-image.md) with the key/IV (AES-256-CBC); assert the ciphertext matches, confirming the packager crypto. |
| SPEC-007-R005/R007 | Place a stock packaged image at `upk/upd_pk0.bin`; assert it is staged, logged in `UpdateLog.txt`, and applied on reboot; a logged file is skipped. |
| SPEC-007-R009 | Build the update-trigger payload [vectors/ota-trigger-start.hex](vectors/ota-trigger-start.hex) (class 0x1a sub 3): opcode 0x01 at byte 0, URL at offset 4, 0xcc bytes total. |
| SPEC-007-R012 | Assert a bad/short image leaves the running application intact. |
| SPEC-008-R001/R002 | After a password change, connect still authenticates and no discovery response leaks the password. |
| SPEC-009-R001..R008 | Provision via `wifi.txt`; assert join + persist, "already configured" on re-boot (no loop), identity preserved. |

`TBD-hardware` requirements (e.g. SPEC-002-R013, SPEC-004-R011, SPEC-006-R014,
SPEC-007-R013, SPEC-008-R010, SPEC-009-R012) are listed in
[../docs/protocol/99-open-points.md](../docs/protocol/99-open-points.md) and are
not yet testable from this document set alone.
