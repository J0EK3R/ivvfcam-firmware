# Firmware versions

Metadata for the firmware version this documentation was assembled against. **No
firmware binaries and no download links are kept in this repository** - only the
version string, size and SHA-256, so an image can be identified unambiguously.

## 1.5.12 (reference)

| Item | Value |
|---|---|
| Version string | starts with `1.5.12` (model/version string, see [../protocol/11-uid-and-identity.md](../protocol/11-uid-and-identity.md)) |
| Packed version code | `0x01050C00` (= 17107968) |
| SoC / platform | Beken BK7256 (RISC-V), Armino SDK 1.5.x generation |
| Video / audio | 640x480 MJPEG, 8 kHz IMA-ADPCM |

### Packaged update image (RBL container, as distributed)

| Item | Value |
|---|---|
| Size | 924320 bytes |
| SHA-256 | `ce43cc698ee42a43981bedd5b4c60c4d50753ff65f55e993951abec1cdfaac7c` |
| Format | RBL container, algorithm `0x0102` (AES-256 + gzip); see [../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md) |

### Decompressed raw application image (derived, for reference)

| Item | Value |
|---|---|
| Size | 1870208 bytes |
| SHA-256 | `5f7a426972277d712d168267df7141e7ac8c2ed54ca8bab728bf733cf5102d59` |

The packaged size equals the raw-plus-container relationship described in
[../protocol/81-ota-image-format.md](../protocol/81-ota-image-format.md)
(96-byte header + compressed/encrypted body).
