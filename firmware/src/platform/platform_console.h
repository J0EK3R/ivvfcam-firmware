/*
 * platform_console.h - UART console output (SDK log console, SPEC-010-R007).
 *
 * Only src/platform may include SDK headers; everything above this layer
 * calls these thin wrappers.
 */
#ifndef IVVFCAM_PLATFORM_CONSOLE_H
#define IVVFCAM_PLATFORM_CONSOLE_H

/* printf-style line output on the SDK console (UART1, 115200 8N1). */
void platform_console_printf(const char *fmt, ...) __attribute__((format(printf, 1, 2)));

#endif /* IVVFCAM_PLATFORM_CONSOLE_H */
