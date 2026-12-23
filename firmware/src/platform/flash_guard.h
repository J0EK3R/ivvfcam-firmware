/*
 * flash_guard.h - link-time flash write guard (SPEC-010-R002/R003).
 *
 * The images perform no flash writes at all.  The linker option
 * -Wl,--wrap=<symbol> redirects every call of the SDK's flash write / erase
 * entry points to the __wrap_<symbol> functions of flash_guard.c, which refuse
 * the operation and log it.  FLASH_GUARD_WRAPPED lists the wrapped symbols, so
 * the build files and check-image.py use one single list.
 */
#ifndef IVVFCAM_FLASH_GUARD_H
#define IVVFCAM_FLASH_GUARD_H

/* Space separated list of the wrapped SDK symbols (kept in sync with flash_guard.c). */
#define FLASH_GUARD_WRAPPED \
	"bk_flash_write_bytes bk_flash_erase_sector bk_flash_erase_block " \
	"bk_spec_flash_write_bytes bk_flash_partition_write"

#endif /* IVVFCAM_FLASH_GUARD_H */
