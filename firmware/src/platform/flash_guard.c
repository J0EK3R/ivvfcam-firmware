/*
 * flash_guard.c - refuses SDK flash data writes and erases (SPEC-010-R002/R003).
 *
 * Linked with -Wl,--wrap=<name> for each function below (list: guard_symbols.txt).  Each wrapper only
 * logs "FLASH-GUARD blocked ..." and returns a generic failure (-1, the SDK's
 * BK_FAIL).  No SDK header is included: argument types are plain integers,
 * which matches the SDK prototypes (bk_partition_t is an enum = int).
 *
 * NOT blocked: reads, and writes of the flash chip's status register (protection bits,
 * quad-enable bit) by the SDK flash driver.  They happen on three paths: the driver init
 * (protect type, line mode), the PHY adapter table of the prebuilt Wi-Fi/RF library (switch
 * protection off / on around calibration saves) and the power-save suspend/resume.  These bits
 * are non-volatile; see firmware/README.md "Flash write policy".
 */
#include <stdint.h>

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

/* start_cpu1_core(): the SDK power manager calls this when a CPU1-side module is
 * powered on.  Image A/B never need CPU1 (SPEC-010-R005); the CPU1 code that may
 * still sit in flash belongs to the old firmware, so it is not started. */
void __wrap_start_cpu1_core(void)
{
	platform_console_printf("CPU1-GUARD: start_cpu1_core refused\r\n");
}
