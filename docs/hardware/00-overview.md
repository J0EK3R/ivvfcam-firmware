# 00 - Hardware overview

The iVVFCam is a small battery-powered 2.4 GHz Wi-Fi camera. The reference unit is
a "mini" cube/bullet form factor with a built-in LiPo battery, a micro-USB port
for charging/power, a microSD slot for recordings, a single fixed-focus lens, an
electret microphone, a status LED and an IR-cut / IR-LED night-vision assembly.
There is no speaker on the reference unit (two-way audio is not used on it).

## Block diagram

```
          +-------------------------------------------------+
          |                 Beken BK7256 SoC                |
   lens --+-- image sensor -->| ISP + JPEG/MJPEG encoder    |
          |                    | RISC-V core, RAM            |
   mic ---+-- audio in ------->| audio (IMA-ADPCM)           |
          |                    | 2.4 GHz Wi-Fi (STA/AP) + BLE|--- antenna
          |                    | FatFs                       |--- microSD
          |                    | night mode -> IR-cut / IR-LED|
          +-------------------------------------------------+
          | power: micro-USB -> charger -> regulator -> LiPo |
          +-------------------------------------------------+
```

## Variants

The family ships in several housings and model names; the camera here is the
mini variant identified by a device-type byte of 0x88 in the discovery response
and a model string beginning with the firmware version (see
[../protocol/11-uid-and-identity.md](../protocol/11-uid-and-identity.md)). Other
family members may use H.264 instead of MJPEG and Opus instead of IMA-ADPCM, or
expose an HTTP-CGI interface; those are noted as variants where relevant.

## Reference firmware

- Firmware version: **1.5.12** (see
  [firmware-versions.md](firmware-versions.md) for size and SHA-256).
- SoC: **Beken BK7256** (RISC-V), see [11-soc-bk7256.md](11-soc-bk7256.md).

## Photos

![Reference board, top-down view](img/board-top.png)

*Top-down view of the reference board (full component annotations in
[10-board.md](10-board.md)).*

Own photographs of the board are in [img/](img/) (EXIF stripped). See
[10-board.md](10-board.md) for the annotated board description.
