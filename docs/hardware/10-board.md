# 10 - Board

Description of the main PCB of the reference mini camera, from own photographs
([img/](img/)). Component values are not measured; markings are read from the
photos.

## Overview

A single square PCB (blue solder mask, silkscreen reference "ACRO" and a board id
of the form `HD-X...`). The lens holder sits in the centre; the SoC is directly
below the lens; the battery sits behind/under the board in the housing.

## Components and markings

| Part | Observation |
|---|---|
| SoC | Beken **BK7256** QFN (marking reads `BEKEN` logo, `BK7256...`, second line `CU320KFC` + lot/date). See [11-soc-bk7256.md](11-soc-bk7256.md). |
| Lens | small fixed M7/M8-style lens in a black holder, centre of the board |
| Image sensor | under the lens holder on the main board (no separate module visible) |
| Microphone | round electret capsule next to the lens |
| Crystal | metal-can crystal near the top edge |
| Wi-Fi antenna | thin wire antenna element with a short coax/lead soldered to the board |
| microSD | card slot on the board (silkscreen "MICRO") |
| FPC / ZIF connector | a white flat-flex connector on one board edge (unused on this unit) |
| Power input | micro-USB connector (charge / power), with charger + regulator SOT-23 parts |
| Battery | LiPo pouch cell (yellow kapton) in the housing, 2-wire (red/black) to the board |
| IR-cut / IR-LED | a red/black thin-wire pair runs to a cylindrical holder in the front housing (the IR-cut filter / IR-LED assembly); night mode drives it (see [../protocol/61-control-classes/class-0x13-ir-led.md](../protocol/61-control-classes/class-0x13-ir-led.md)) |
| Status LED | board-edge indicator LED (silkscreen "LED04") |
| Reset | a reset action is available (hold the reset key until the indicator changes); returns the camera to defaults incl. password `8888` |
| Test pads | several unlabelled pads; a UART TX/RX pair was not identified on the photos |

## Photos (see [img/README.md](img/README.md))

- `img/board-top.jpg` - top-down overview (lens, SoC, micro-USB, mic, FPC
  connector, battery, antenna, IR-cut wiring).
- `img/board-angled-1.jpg`, `img/board-angled-2.jpg` - angled views showing the
  board, battery and the front-housing IR-cut/lens assembly.
- `img/soc-closeup.jpg` - macro of the SoC marking.

## Open items

- Identify the UART TX/RX pads (for a boot log / wired flashing).
- Confirm the image-sensor type under the lens holder.
- Confirm the exact IR-cut vs IR-LED wiring on the red/black pair.

These are tracked in [20-hardware-test-results.md](20-hardware-test-results.md).
