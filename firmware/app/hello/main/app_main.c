/*
 * app_main.c - Image A "hello" (task 112, roadmap stage 1).
 *
 * Does exactly two things: print the version banner once and a heartbeat every
 * second.  No Wi-Fi, no SD card, no flash API, CPU1 is not started
 * (SPEC-010-R003/R005).  The SDK's own start-up lines stay visible.
 */
#include "bk_private/bk_init.h"
#include <components/system.h>
#include <os/os.h>

#include "version.h"
#include "platform_console.h"
#include "platform_heartbeat.h"

extern void rtos_set_user_app_entry(beken_thread_function_t entry);

/* Runs in the SDK's user application thread after the system is up. */
void user_app_main(void)
{
	platform_console_printf("\r\niVVFCam-FW hello v" IVVFCAM_VERSION " " IVVFCAM_GIT_DESC
				" (clean-room image, stage 1)\r\n");
	platform_heartbeat_start();
}

/* SDK entry: register the user application and initialise the system. */
int main(void)
{
#if (CONFIG_SYS_CPU0)
	rtos_set_user_app_entry((beken_thread_function_t)user_app_main);
#endif
	bk_init();
	return 0;
}
