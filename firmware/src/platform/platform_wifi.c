/*
 * platform_wifi.c - station join, DHCP and address lookup on the SDK's event system.
 *
 * Flow: event callbacks only record state and log (they run in the SDK event thread); a small
 * supervisor thread restarts the join with back-off (2 s, 4 s ... 30 s) while there is no IP.
 * bk_init() has already initialised event, netif and Wi-Fi before user_app_main runs.
 */
#include <string.h>
#include <components/event.h>
#include <components/netif.h>
#include <components/system.h>
#include <modules/wifi.h>
#include <os/os.h>

#include "platform_console.h"
#include "platform_wifi.h"

#define SUPERVISOR_STACK 3072
#define BACKOFF_START_MS 2000
#define BACKOFF_MAX_MS 30000

static volatile int s_have_ip;           /* set by the got-IP event, cleared on disconnect */
static volatile int s_event_seen;        /* any change since the supervisor last looked */

/* Wi-Fi events: log connect / disconnect with the reason code. */
static int wifi_event_cb(void *arg, event_module_t module, int event_id, void *data)
{
	(void)arg; (void)module;
	if (event_id == EVENT_WIFI_STA_CONNECTED) {
		platform_console_printf("sta: associated ssid=%s\r\n", ((wifi_event_sta_connected_t *)data)->ssid);
	} else if (event_id == EVENT_WIFI_STA_DISCONNECTED) {
		platform_console_printf("sta: disconnected reason=%d\r\n",
					((wifi_event_sta_disconnected_t *)data)->disconnect_reason);
		s_have_ip = 0;
		s_event_seen = 1;
	}
	return BK_OK;
}

/* Netif events: DHCP finished -> remember it and log the address. */
static int netif_event_cb(void *arg, event_module_t module, int event_id, void *data)
{
	(void)arg; (void)module;
	if (event_id == EVENT_NETIF_GOT_IP4) {
		platform_console_printf("sta up ip=%s\r\n", ((netif_event_got_ip4_t *)data)->ip);
		s_have_ip = 1;
		s_event_seen = 1;
	} else if (event_id == EVENT_NETIF_DHCP_TIMEOUT) {
		platform_console_printf("sta: dhcp timeout\r\n");
	}
	return BK_OK;
}

/* Restart the join while no address is held; exponential back-off between attempts. */
static void supervisor_task(beken_thread_arg_t arg)
{
	uint32_t wait_ms = BACKOFF_START_MS;

	(void)arg;
	for (;;) {
		rtos_delay_milliseconds(wait_ms);
		if (s_have_ip) {
			wait_ms = BACKOFF_START_MS;     /* connected: check again soon after a drop */
			continue;
		}
		platform_console_printf("sta: no ip yet, restarting join (retry in %u ms)\r\n", (unsigned)wait_ms);
		bk_wifi_sta_stop();
		bk_wifi_sta_start();
		wait_ms = (wait_ms * 2 > BACKOFF_MAX_MS) ? BACKOFF_MAX_MS : wait_ms * 2;
	}
}

int platform_wifi_start(const char *ssid, const char *pwd)
{
	wifi_sta_config_t cfg = WIFI_DEFAULT_STA_CONFIG();
	beken_thread_t th;

	strncpy(cfg.ssid, ssid, WIFI_SSID_STR_LEN - 1);
	strncpy(cfg.password, pwd, WIFI_PASSWORD_LEN - 1);
	if (bk_event_register_cb(EVENT_MOD_WIFI, EVENT_ID_ALL, wifi_event_cb, NULL) != BK_OK ||
	    bk_event_register_cb(EVENT_MOD_NETIF, EVENT_ID_ALL, netif_event_cb, NULL) != BK_OK) {
		platform_console_printf("sta: event registration failed\r\n");
		return -1;
	}
	if (bk_wifi_sta_set_config(&cfg) != BK_OK || bk_wifi_sta_start() != BK_OK) {
		platform_console_printf("sta: start failed\r\n");
		return -1;
	}
	platform_console_printf("sta: joining ssid=%s\r\n", ssid);
	return rtos_create_thread(&th, BEKEN_APPLICATION_PRIORITY, "ivv_wifi",
				  supervisor_task, SUPERVISOR_STACK, 0) == BK_OK ? 0 : -1;
}

int platform_wifi_get_identity(disc_identity_t *id)
{
	netif_ip4_config_t ip4;

	if (!s_have_ip || bk_netif_get_ip4_config(NETIF_IF_STA, &ip4) != BK_OK)
		return 0;
	if (discovery_parse_ipv4(ip4.ip, id->ip) || discovery_parse_ipv4(ip4.mask, id->netmask) ||
	    discovery_parse_ipv4(ip4.gateway, id->gateway) || discovery_parse_ipv4(ip4.dns, id->dns))
		return 0;
	return bk_get_mac(id->mac, MAC_TYPE_STA) == BK_OK;   /* read-only */
}
