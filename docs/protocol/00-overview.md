# 00 - Protocol overview

The iVVFCam camera speaks a vendor "TEG" peer-to-peer (P2P) protocol over UDP,
plus an optional TCP transport. On the local network the camera can be
discovered, connected to, controlled and streamed from **without any cloud
server**. Remote access (over the internet) additionally uses rendezvous/relay
servers, which are out of scope for this project.

## Layered model

```
+-------------------------------------------------------------+
| Application: live A/V, settings, SD card, update, ...       |
+-------------------------------------------------------------+
| Control commands (class/sub) and A/V frames                 |  2TEG records
+-------------------------------------------------------------+
| Session layer: record framing, session id, ACK/NAK, retransmit
|   - over UDP (primary)      : 2TEG records on the session port
|   - over TCP (optional)     : 2TEG records wrapped in 3TEG
+-------------------------------------------------------------+
| Setup: discovery (search/info) + connect handshake          |  1TEG (+ UDP 17900)
+-------------------------------------------------------------+
| UDP / IPv4 on the local Wi-Fi network                       |
+-------------------------------------------------------------+
```

- **Discovery** happens over UDP broadcast; two discovery families exist (a
  `1TEG` search on UDP 10104 and a separate info responder on UDP 17900). See
  [10-discovery.md](10-discovery.md).
- **Connection** is a short `1TEG` request/response that returns a **session id**
  and the camera's session UDP port. See [30-connection.md](30-connection.md).
- Everything afterwards is **`2TEG` records** on that UDP session: control
  commands (type 1), control responses (type 2), A/V fragments (type 3), ACK/NAK
  (type 4). See [20-transport.md](20-transport.md) and [50-media.md](50-media.md).

## Ports

| Port | Transport | Role |
|---|---|---|
| 10104 | UDP | LAN search request/response (`1TEG`) |
| 17900 | UDP | Second discovery family: device info response |
| (dynamic) | UDP | Session port, reported in the search reply; connect + all `2TEG` records go here |
| 10105 | TCP | Optional reliable transport (`3TEG`-wrapped `2TEG`) |

The session UDP port is assigned by the camera and **changes when the camera
service restarts** (e.g. after a reboot or a settings change); a client must
re-run discovery to learn the current port (observed on the device).

## LAN-only vs. cloud

| Capability | Needs a server? |
|---|---|
| Discover the camera on the LAN | No |
| Connect, authenticate, keepalive | No |
| Live video / audio | No |
| Settings, PTZ (where present), time sync | No |
| SD card: status, record config, file list, playback, download, format | No |
| Wi-Fi provisioning (AP mode or SD-card file) | No |
| Remote (internet) view, relay, push alarms, cloud recording | Yes |
| Online firmware update download | Yes (the image is fetched over the internet) |

Local operation with the internet blocked has been confirmed on the real camera:
with all WAN traffic from the camera blocked, discovery, connect
(password-authenticated), and MJPEG + audio streaming still work and remain
stable (observed 2026-12-02). See
[../hardware/20-hardware-test-results.md](../hardware/20-hardware-test-results.md).

## Security posture (summary)

The LAN session is **not encrypted** and the only access control is a password
(4-digit default) carried in the connect request. Any host on the same network
can discover and attempt to connect to the camera. Keep the camera on an
isolated VLAN/SSID. Details and the discovery-time password-exposure issue are in
[40-authentication.md](40-authentication.md) and
[90-state-and-records.md](90-state-and-records.md).
