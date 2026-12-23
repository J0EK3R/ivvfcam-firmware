/*
 * discovery.h - LAN discovery responders as pure functions (SPEC-001).
 *
 * No SDK includes (host-testable): the platform layer receives a datagram, calls one of
 * the handlers with the device identity and sends the returned bytes.  Handlers return the
 * reply length, or 0 when the request must be ignored.
 *
 *  - UDP 10104 "1TEG" search: request 20 bytes (R002), reply 76 bytes (R003, R005, R006).
 *  - UDP 17900 info: request 8 bytes with len == datagram size (R013), reply 240 bytes of
 *    type 0x05 (R007..R009, R014); the password field stays zero (R010).
 */
#ifndef IVVFCAM_DISCOVERY_H
#define IVVFCAM_DISCOVERY_H

#include <stddef.h>
#include <stdint.h>

#define DISC_SEARCH_REQUEST_LEN 20
#define DISC_SEARCH_REPLY_LEN 76
#define DISC_INFO_REQUEST_LEN 8
#define DISC_INFO_REPLY_LEN 240
#define DISC_UID_SIZE 32          /* UID slot size in both replies */

/* Identity and addressing of this device, filled by the platform layer. */
typedef struct {
	uint8_t ip[4];                /* own LAN IPv4, network order */
	uint8_t netmask[4];
	uint8_t gateway[4];
	uint8_t dns[4];
	uint8_t mac[6];
	char uid[DISC_UID_SIZE];      /* NUL-terminated, at most 31 characters */
	char model[15];               /* at most 14 characters (SPEC-001-R009) */
	uint16_t session_port;        /* host order; reported big endian at item +0x12 (R005) */
} disc_identity_t;

/* Handle a datagram received on UDP 10104; writes DISC_SEARCH_REPLY_LEN bytes to out. */
size_t discovery_handle_10104(const uint8_t *req, size_t len, const disc_identity_t *id, uint8_t *out);

/* Handle a datagram received on UDP 17900; *seq is the device's own response counter. */
size_t discovery_handle_17900(const uint8_t *req, size_t len, const disc_identity_t *id,
			      uint16_t *seq, uint8_t *out);

/* SPEC-001-R004: where a search reply goes: [0] 255.255.255.255, [1] requester, [2] requester x.x.x.255. */
void discovery_search_targets(const uint8_t requester_ip[4], uint8_t out[3][4]);

/* Build the explicit test identity "IVVTEST-<12 hex MAC, upper case>-000000" (27 characters). */
void discovery_test_uid(const uint8_t mac[6], char out[DISC_UID_SIZE]);

/* Parse a dotted-quad IPv4 string ("192.168.1.50") into 4 bytes; returns 0 on success, -1 on a
 * malformed string.  Used by the platform layer to convert the SDK's address strings. */
int discovery_parse_ipv4(const char *text, uint8_t out[4]);

#endif /* IVVFCAM_DISCOVERY_H */
