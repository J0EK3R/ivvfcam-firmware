/*
 * platform_heartbeat.c - 1 Hz heartbeat task (image A: banner + heartbeat only).
 */
#include <os/os.h>

#include "platform_console.h"
#include "platform_heartbeat.h"

#define HB_STACK_BYTES 2048            /* small: the task only prints */

/* Thread body: print a counter and the uptime, then sleep one second. */
static void heartbeat_task(beken_thread_arg_t arg)
{
	unsigned n = 0;
	(void)arg;
	for (;;) {
		platform_console_printf("hb %u up=%us\r\n", n, n);
		n++;
		rtos_delay_milliseconds(1000);
	}
}

void platform_heartbeat_start(void)
{
	beken_thread_t th;
	rtos_create_thread(&th, BEKEN_APPLICATION_PRIORITY, "ivv_hb",
			   heartbeat_task, HB_STACK_BYTES, 0);
}
