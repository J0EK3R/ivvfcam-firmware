/*
 * wifi_txt.h - parser for the SD card file 1:/wifi.txt (SPEC-009 section 1).
 *
 * Pure C, no SDK includes (host-testable).  The caller reads the file into a
 * buffer and hands it over; this module never touches storage.
 *
 * Rules implemented (SPEC-009):
 *  - R002: keys are lowercase and case-sensitive; "wifi:" must appear before "pwd:"
 *          (a "pwd:" line in front of the "wifi:" line does not count).
 *  - R003: only TRAILING bytes <= 0x1F or >= 0xFE are trimmed; spaces are kept and
 *          nothing is trimmed at the front (a space after the colon belongs to the value).
 *  - R004: an empty password is valid (open network); an empty SSID is rejected.
 *  - R005 case 1: the factory template pair MY-WIFI / WF-PWD means "no config".
 * Lines end with LF or CRLF (the CR is a trailing byte <= 0x1F and is trimmed).
 * Other lines are ignored.
 *
 * Deviation: the pwd: line may be any later line, not only the next one.
 */
#ifndef IVVFCAM_WIFI_TXT_H
#define IVVFCAM_WIFI_TXT_H

#include <stddef.h>
#include <stdint.h>

#define WIFI_TXT_SSID_MAX 32   /* IEEE 802.11 SSID length limit */
#define WIFI_TXT_PWD_MAX 63    /* WPA2 passphrase length limit */

/* Parsed credentials (NUL-terminated copies). */
typedef struct {
	char ssid[WIFI_TXT_SSID_MAX + 1];
	char pwd[WIFI_TXT_PWD_MAX + 1];
} wifi_txt_t;

/* Result of wifi_txt_parse(). Only WIFI_TXT_OK means "join this network". */
typedef enum {
	WIFI_TXT_OK = 0,          /* usable SSID + password */
	WIFI_TXT_TEMPLATE,        /* MY-WIFI / WF-PWD factory template: no config (R005.1) */
	WIFI_TXT_EMPTY_SSID,      /* "wifi:" line present but SSID empty (R004) */
	WIFI_TXT_MISSING_KEY,     /* no "wifi:" line, or no "pwd:" line after it (R002, R004) */
	WIFI_TXT_TOO_LONG,        /* SSID > 32 or password > 63 bytes */
	WIFI_TXT_BAD_CHARS        /* NUL byte inside a value */
} wifi_txt_result_t;

/* Parse buf[0..len) into out (out is zeroed first). */
wifi_txt_result_t wifi_txt_parse(const uint8_t *buf, size_t len, wifi_txt_t *out);

/* Short human readable name of a result, for log lines. */
const char *wifi_txt_result_name(wifi_txt_result_t r);

#endif /* IVVFCAM_WIFI_TXT_H */
