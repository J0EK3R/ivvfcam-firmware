/*
 * platform_wifi.h - Wi-Fi station join with the SDK defaults (image B).
 *
 * The credentials live only in RAM (nothing is stored, SPEC-010-R002/R003 deviation from
 * SPEC-009-R005 documented in firmware/README.md).  Country, channel and power save stay at
 * the SDK defaults (Q-0009).
 */
#ifndef IVVFCAM_PLATFORM_WIFI_H
#define IVVFCAM_PLATFORM_WIFI_H

#include "discovery.h"

/* Register the event handlers, configure the station and start joining; keeps retrying with
 * back-off in its own thread.  Returns 0 if the join was started. */
int platform_wifi_start(const char *ssid, const char *pwd);

/* 1 once DHCP delivered an address; fills id->ip/netmask/gateway/dns/mac then. */
int platform_wifi_get_identity(disc_identity_t *id);

#endif /* IVVFCAM_PLATFORM_WIFI_H */
