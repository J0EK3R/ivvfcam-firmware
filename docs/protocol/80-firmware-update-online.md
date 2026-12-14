# 80 - Online firmware update (check and download)

The camera family can check for and download a firmware update over the internet.
This is the one capability in this document set that needs an external server; it
is documented for completeness and for an interoperable self-served update on the
LAN. The image container is in [81-ota-image-format.md](81-ota-image-format.md).

## Update check (query)

A client (or the camera on its OTA path) issues an HTTP GET to the update server:

```
GET /upk/queryUpgrade?UPKType=<n>&UPKTypeString=<s>&CurrVer=<n>&lng=<lang> HTTP/1.1
Host: <server IP as dotted quad>
User-Agent: iWFCam App          <- wire constant (sent verbatim on the wire)
Accept: text/xml (application/json)
Accept-Language: <lang>
```

- The `User-Agent` value `iWFCam App` is a **wire constant**: it is transmitted
  byte-for-byte, so an interoperable client reproduces it exactly. This is the one
  permitted occurrence of the older vendor name in this repository (see
  [../../CLEANROOM.md](../../CLEANROOM.md)).
- `Host:` must be the server's **IP address** (a dotted quad). Using the host name
  can be rejected by the front end.
- `UPKType`, `UPKTypeString` and `CurrVer` are derived from the camera's model
  string (see below). `lng` is a short language tag (e.g. `en`).

### Deriving the query parameters from the model string

The model string (e.g. `"<version> <token> <tag>,"`, see
[11-uid-and-identity.md](11-uid-and-identity.md)) is parsed as:

- **CurrVer** = the numeric version before the first space, packed as
  `a<<24 | b<<16 | c<<8 | d` for a version `a.b.c[.d]`. For version `1.5.12` this
  is `0x01050C00` (= 17107968 decimal; reproducible, see
  [../../specs/vectors/version-code.md](../../specs/vectors/version-code.md)).
- **UPKTypeString** = the last word of the model (the device tag).
- **UPKType** = a numeric code chosen from the tag (a specific value for tags
  beginning with a particular prefix, otherwise a default "unknown-tag" code).

The middle token of the model string is used by neither parse.

## Update-check response

The server answers with a small document the client parses for:
`statusCode` (200 = update available, 204 = none), an `Id`, `UpkVerCode`
(offered version), `FileSizeKb`, a memo, and a release time. There is no hash
field in the response.

**Observed (2026-12-06):** querying with the current version (1.5.12) returned
`204` (no update); querying with an older version (1.5.0) returned `200` offering
the 1.5.12 image. So the "only upgrade" rule is enforced by the **server**, not
by the camera. (`CurrVer = 0` is rejected by the server.)

## Download

```
GET /upk/download?id=<Id>&UPKType=<n>&UPKTypeString=<s>&CurrVer=<n> HTTP/1.1
Host: <server IP>
User-Agent: iWFCam App          <- wire constant
Accept-Language: <lang>
```

The body is the packaged update image (see
[81-ota-image-format.md](81-ota-image-format.md)). The client/device accepts it
when the HTTP status is 200 and the body is at least ~1 KiB; integrity is checked
via the image's own CRC fields (and the compression CRC on inflate), not via any
server-provided hash.

## Self-served update on the LAN

Because the camera validates the image itself (not the server), a LAN-only update
needs only: an HTTP/1.1 server reachable by the camera that answers the download
GET with `200`, a correct `Content-Length`, and the packaged image as the body.
How the camera is told to fetch it (the update trigger) is covered by control
class 0x1a sub 3 (see
[61-control-classes/class-0x1a-update.md](61-control-classes/class-0x1a-update.md));
note that on the reference build that trigger is accepted but not acted upon, so on
that build the working route is the SD-card update
([72-sdcard-firmware-update.md](72-sdcard-firmware-update.md)).
