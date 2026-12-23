/*
 * platform_sd.c - read-only file read from the SD card through the SDK's FatFs port.
 *
 * ONLY src/platform may include SDK headers.  The FatFs volume "1:" is DISK_NUMBER_SDIO_SD
 * (SPEC-006 / SPEC-009-R001).  Which SoC pins the camera's card socket uses is board
 * knowledge the SDK default may not match: if the card cannot be mounted the caller just
 * logs it (hardware status TBD-hardware, see docs/hardware/22-stage1-bringup.md step E3).
 */
#include <string.h>
#include <os/mem.h>
#include "ff.h"
#include "diskio.h"

#include "platform_console.h"
#include "platform_sd.h"

platform_sd_result_t platform_sd_read_file(const char *path, uint8_t *buf, size_t cap, size_t *len)
{
	FATFS *fs;
	FIL file;
	FRESULT fr;
	UINT got = 0;
	platform_sd_result_t res = PLATFORM_SD_OK;

	*len = 0;
	fs = os_malloc(sizeof(FATFS));
	if (fs == NULL)
		return PLATFORM_SD_NO_MEMORY;
	fr = f_mount(fs, "1:", 1);            /* 1 = mount now (forces card initialisation) */
	if (fr != FR_OK) {
		platform_console_printf("sd: mount failed fatfs=%d\r\n", (int)fr);
		os_free(fs);
		return PLATFORM_SD_MOUNT_FAILED;
	}
	fr = f_open(&file, path, FA_READ);    /* FA_READ only: nothing is ever created or written */
	if (fr != FR_OK) {
		platform_console_printf("sd: open %s failed fatfs=%d\r\n", path, (int)fr);
		res = PLATFORM_SD_NO_FILE;
	} else {
		fr = f_read(&file, buf, (UINT)cap, &got);
		if (fr != FR_OK) {
			platform_console_printf("sd: read failed fatfs=%d\r\n", (int)fr);
			res = PLATFORM_SD_READ_FAILED;
		} else {
			*len = got;
		}
		f_close(&file);
	}
	f_mount(NULL, "1:", 0);               /* release the volume (no write happens on unmount) */
	os_free(fs);
	return res;
}
