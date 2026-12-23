/*
 * platform_sd.h - read-only access to a file on the SD card (FatFs drive "1:").
 *
 * Only reads: the card is mounted, one file is opened with FA_READ and read, and nothing is
 * ever created, written or deleted (SPEC-010-R002 spirit; deviation from SPEC-009-R007, which
 * would recreate a missing wifi.txt).
 */
#ifndef IVVFCAM_PLATFORM_SD_H
#define IVVFCAM_PLATFORM_SD_H

#include <stddef.h>
#include <stdint.h>

/* Result codes of platform_sd_read_file(); the log shows the FatFs code for details. */
typedef enum {
	PLATFORM_SD_OK = 0,
	PLATFORM_SD_NO_MEMORY,   /* FATFS work area could not be allocated */
	PLATFORM_SD_MOUNT_FAILED,/* no card / unsupported file system / card not ready */
	PLATFORM_SD_NO_FILE,     /* mounted, but the file cannot be opened */
	PLATFORM_SD_READ_FAILED
} platform_sd_result_t;

/* Mount drive 1:, read up to cap bytes of `path` into buf; *len = bytes read. */
platform_sd_result_t platform_sd_read_file(const char *path, uint8_t *buf, size_t cap, size_t *len);

#endif /* IVVFCAM_PLATFORM_SD_H */
