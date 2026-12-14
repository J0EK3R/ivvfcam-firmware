# Control class 0x50 - reboot

Reboots the camera. Framing is the generic control command (type 1, see
[../60-control-commands.md](../60-control-commands.md)).

## Command

| field | value |
|---|---|
| class | 0x50 |
| sub | 0 |
| n | 0 (empty payload) |

The full record is 28 bytes (0x1c). It is sent **twice**, about 200 ms apart, for
reliability over UDP (the same best-effort pattern as the SD format command).

Full record bytes (session id S as a little-endian u32):
`32 54 45 47 01 00 14 00 <S u32> 50 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00`
(see [../../../specs/vectors/reboot.hex](../../../specs/vectors/reboot.hex)).

## Effect

The camera reboots. The session UDP port changes across a reboot, so a client
must re-run discovery afterwards to reconnect (see
[../30-connection.md](../30-connection.md)).

Reboot behaviour triggered by this command has not been exercised on real
hardware here (`TBD-hardware`), but the session-port-changes-across-reboot
behaviour is confirmed independently (see
[../../hardware/20-hardware-test-results.md](../../hardware/20-hardware-test-results.md)).
