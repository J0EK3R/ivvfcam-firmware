/*
 * app_main.c - Image B "net" (task 112, roadmap stages 2 and 3, bounded first cut).
 *
 * Image A (banner + heartbeat) plus:
 *   boot thread: read 1:/wifi.txt once (SPEC-009-R001) -> parse -> join the network -> start the
 *   UDP 10104 / 17900 discovery responders with an explicit test identity.
 * Nothing is stored: the credentials stay in RAM and wifi.txt is neither rewritten nor
 * recreated (deviation from SPEC-009-R005/R007, because SPEC-010-R002/R003 forbid flash writes).
 * Without a usable file the image only logs the reason and keeps the heartbeat.
 */
#include "bk_private/bk_init.h"
#include <components/system.h>
#include <os/os.h>

#include "version.h"
#include "platform_console.h"
#include "platform_heartbeat.h"
#if (CONFIG_SYS_CPU0)
#include "wifi_txt.h"
#include "platform_net.h"
#include "platform_sd.h"
#include "platform_wifi.h"
#endif

#define BOOT_STACK 6144
#define WIFI_FILE_CAP 512         /* >= 256 bytes as SPEC-009-R003 requires */

extern void rtos_set_user_app_entry(beken_thread_function_t entry);

#if (CONFIG_SYS_CPU0)
/* One-shot boot thread: provisioning and network bring-up. */
static void net_boot_task(beken_thread_arg_t arg)
{
	static uint8_t file[WIFI_FILE_CAP];
	wifi_txt_t cfg;
	size_t len = 0;
	platform_sd_result_t sd;
	wifi_txt_result_t pr;

	(void)arg;
	sd = platform_sd_read_file("1:/wifi.txt", file, sizeof(file), &len);
	if (sd != PLATFORM_SD_OK) {
		platform_console_printf("wifi.txt: no usable config (sd error %d)\r\n", (int)sd);
		goto done;
	}
	pr = wifi_txt_parse(file, len, &cfg);
	if (pr != WIFI_TXT_OK) {
		platform_console_printf("wifi.txt: no usable config (%s)\r\n", wifi_txt_result_name(pr));
		goto done;
	}
	platform_console_printf("wifi.txt: ssid=%s (%u bytes read)\r\n", cfg.ssid, (unsigned)len);
	if (platform_wifi_start(cfg.ssid, cfg.pwd) == 0)
		platform_net_start();
done:
	rtos_delete_thread(NULL);
}
#endif /* CONFIG_SYS_CPU0 */

/* Runs in the SDK's user application thread after the system is up. */
void user_app_main(void)
{
	platform_console_printf("\r\niVVFCam-FW net v" IVVFCAM_VERSION " " IVVFCAM_GIT_DESC
				" (clean-room image, stage 2/3)\r\n");
	platform_heartbeat_start();
#if (CONFIG_SYS_CPU0)
	{
		beken_thread_t th;

		rtos_create_thread(&th, BEKEN_APPLICATION_PRIORITY, "ivv_boot", net_boot_task, BOOT_STACK, 0);
	}
#endif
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
