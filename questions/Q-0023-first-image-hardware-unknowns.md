# Q-0023 - Hardware facts the first built images depend on

- **Status:** needs-hardware
- **Raised:** 2026-12-23
- **Spec affected:** SPEC-010 (section 2 CRC block order, R004, R006), SPEC-009-R001
- **Doc affected:** docs/hardware/22-stage1-bringup.md (step E), firmware/README.md

## Question

The first own images (task 112, `firmware/`) were built with the public SDK and a public
toolchain. Which of the following hold on the real camera?

1. Does the camera's bootloader hand control to an application built this way (public
   toolchain, prebuilt SDK libraries, `__global_pointer$ = 0` workaround) - UART banner appears? (The
   workaround is unproven for 8181 Andes custom instruction words in the prebuilt libraries that the public
   objdump cannot decode.)
2. Does the wired flash tool take the physical CRC-block file as is (written byte for byte at
   `0x011000`), or does it add block CRCs itself? (SPEC-010-R006 says physical form; the tool
   behaviour is not documented publicly.)
3. Does the camera's SD socket use the SDK default pins, so that drive `1:` mounts in image B?
4. The SDK flash driver writes the flash chip's status register (protection / quad-enable bits; not refused).
   Does the chip keep working, and does the wired tool still write after a custom image has run?
5. Does the SDK start-up (watchdog 8 s / 16 s), with all flash data writes refused by the guard (`FLASH-GUARD blocked ...`
   lines), run without hanging or looping?

## Answer

Open. The procedure that answers each point is step E of
[docs/hardware/22-stage1-bringup.md](../docs/hardware/22-stage1-bringup.md); results go into the
checklist rows E1..E4 there.

- Resulting spec change: none yet
- Resulting doc change: none yet
- Vector added/updated: none
