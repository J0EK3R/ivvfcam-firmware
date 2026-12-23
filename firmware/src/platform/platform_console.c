/*
 * platform_console.c - UART console output through the SDK raw log macro.
 *
 * BK_LOG_RAW is always compiled in (log level NONE), unlike BK_LOGI which the
 * release configuration strips.
 */
#include <stdarg.h>
#include <stdio.h>
#include <components/log.h>

#include "platform_console.h"

/* Format into a local buffer and emit it as one raw log call. */
void platform_console_printf(const char *fmt, ...)
{
	char line[160];                    /* long enough for every message we print */
	va_list ap;

	va_start(ap, fmt);
	vsnprintf(line, sizeof(line), fmt, ap);
	va_end(ap);
	BK_LOG_RAW("%s", line);
}
