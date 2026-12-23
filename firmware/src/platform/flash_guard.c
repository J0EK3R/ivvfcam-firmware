/*
 * flash_guard.c - refuses every SDK flash write/erase (SPEC-010-R002/R003).
 *
 * Linked with -Wl,--wrap=<name> for each function below.  Each wrapper only
 * logs "FLASH-GUARD blocked ..." and returns a generic failure (-1, the SDK's
 * BK_FAIL).  No SDK header is included: argument types are plain integers,
 * which matches the SDK prototypes (bk_partition_t is an enum = int).
 *
 * Not blocked on purpose: reads, and the status-register accesses the SDK's
 * own flash driver start-up performs for quad mode / protection (they are not
 * data writes); this is documented in firmware/README.md.
 */
#include <stdint.h>

#include "flash_guard.h"
#include "platform_console.h"

#define GUARD_FAIL (-1)   /* SDK BK_FAIL */

/* bk_flash_write_bytes(address, buf, size) */
int __wrap_bk_flash_write_bytes(uint32_t address, const uint8_t *buf, uint32_t size)
{
	(void)buf;
	platform_console_printf("FLASH-GUARD blocked write addr=0x%x len=%u\r\n",
				(unsigned)address, (unsigned)size);
	return GUARD_FAIL;
}

/* bk_flash_erase_sector(address): 4 KiB erase */
int __wrap_bk_flash_erase_sector(uint32_t address)
{
	platform_console_printf("FLASH-GUARD blocked erase-sector addr=0x%x\r\n", (unsigned)address);
	return GUARD_FAIL;
}

/* bk_flash_erase_block(address): 64 KiB erase */
int __wrap_bk_flash_erase_block(uint32_t address)
{
	platform_console_printf("FLASH-GUARD blocked erase-block addr=0x%x\r\n", (unsigned)address);
	return GUARD_FAIL;
}

/* bk_spec_flash_write_bytes(partition, buf, size, offset): read-modify-write helper */
int __wrap_bk_spec_flash_write_bytes(int partition, const uint8_t *buf, uint32_t size, uint32_t offset)
{
	(void)buf;
	platform_console_printf("FLASH-GUARD blocked spec-write part=%d off=0x%x len=%u\r\n",
				partition, (unsigned)offset, (unsigned)size);
	return GUARD_FAIL;
}

/* bk_flash_partition_write(partition, buf, offset, len) */
int __wrap_bk_flash_partition_write(int partition, const uint8_t *buf, uint32_t offset, uint32_t len)
{
	(void)buf;
	platform_console_printf("FLASH-GUARD blocked partition-write part=%d off=0x%x len=%u\r\n",
				partition, (unsigned)offset, (unsigned)len);
	return GUARD_FAIL;
}
