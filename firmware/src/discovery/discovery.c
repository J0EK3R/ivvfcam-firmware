/*
 * discovery.c - UDP 10104 / 17900 responders, see discovery.h (SPEC-001).
 */
#include <stdio.h>
#include <string.h>

#include "discovery.h"

/* ---- UDP 10104 search (SPEC-001 section 1) ---- */
#define SEARCH_CMD_REQUEST 0x000b
#define SEARCH_CMD_REPLY 0x000c
#define SEARCH_REQ_PLEN 0x000c          /* payload length of the request (R002) */
#define SEARCH_REPLY_PLEN 0x0044        /* one item: 4 + 4 + 60 bytes */
#define ITEM_OFFSET 0x10                /* item start in the reply */
#define ITEM_VERSION 0x200              /* >= 0x100: item +0x3a carries the hash level */
#define ITEM_HASH_LEVEL 1               /* as observed on the reference unit */

/* ---- UDP 17900 info (SPEC-001 section 2) ---- */
#define INFO_TYPE_REQUEST 0x00
#define INFO_TYPE_RESPONSE 0x05
#define INFO_HDR 8
#define INFO_DEVICE_TYPE 0x88           /* R014 */
#define INFO_FLAG 1                     /* "an own device should send 1" */
#define P_DEVTYPE 0x0a                  /* payload offsets from SPEC-001-R014 / R009 */
#define P_FLAG 0x0b
#define P_IP 0x0c
#define P_MASK 0x10
#define P_GW 0x14
#define P_DNS 0x18
#define P_MAC 0x1c
#define P_MODEL 0x24
#define P_MODEL_SLOT 16
#define P_UID 0xb4

static void put_le16(uint8_t *p, uint16_t v) { p[0] = v & 0xff; p[1] = v >> 8; }
static void put_le32(uint8_t *p, uint32_t v) { put_le16(p, v & 0xffff); put_le16(p + 2, v >> 16); }
static uint16_t get_le16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t get_le32(const uint8_t *p) { return get_le16(p) | ((uint32_t)get_le16(p + 2) << 16); }

/* strlen() limited to max bytes (strnlen is POSIX, not C11). */
static size_t bounded_len(const char *s, size_t max)
{
	size_t n = 0;

	while (n < max && s[n] != '\0')
		n++;
	return n;
}

/* Copy a C string into a fixed slot, always leaving room for the NUL terminator. */
static void put_string(uint8_t *dst, size_t slot, const char *s)
{
	size_t n = bounded_len(s, slot - 1);

	memcpy(dst, s, n);
}

size_t discovery_handle_10104(const uint8_t *req, size_t len, const disc_identity_t *id, uint8_t *out)
{
	uint8_t *item = out + ITEM_OFFSET;

	/* R002: exactly 20 bytes, magic "1TEG", command 0x000b, payload length 0x000c. */
	if (len != DISC_SEARCH_REQUEST_LEN || memcmp(req, "1TEG", 4) != 0 ||
	    get_le16(req + 4) != SEARCH_CMD_REQUEST || get_le16(req + 6) != SEARCH_REQ_PLEN)
		return 0;
	memset(out, 0, DISC_SEARCH_REPLY_LEN);
	memcpy(out, "1TEG", 4);
	put_le16(out + 4, SEARCH_CMD_REPLY);
	put_le16(out + 6, SEARCH_REPLY_PLEN);
	put_le32(out + 8, 1);                       /* as observed */
	put_le32(out + 12, 1);                      /* item count */
	put_le32(item + 0x00, ITEM_VERSION);
	/* +0x04/+0x08 server ids and +0x0c/+0x10 public address stay 0: not logged in (R006). */
	item[0x12] = id->session_port >> 8;         /* R005: session port, big endian */
	item[0x13] = id->session_port & 0xff;
	memcpy(item + 0x14, id->ip, 4);             /* R005: LAN address, network order */
	put_string(item + 0x18, DISC_UID_SIZE, id->uid);
	/* +0x38 secondary port 0; +0x3a hash level; +0x3b extension flag 0. */
	item[0x3a] = ITEM_HASH_LEVEL;
	return DISC_SEARCH_REPLY_LEN;
}

size_t discovery_handle_17900(const uint8_t *req, size_t len, const disc_identity_t *id,
			      uint16_t *seq, uint8_t *out)
{
	uint8_t *pl = out + INFO_HDR;
	size_t model_len;

	/* R013: a request is type 0, sub 0, len field == 8 == datagram size; anything else
	 * (type 3 provisioning, type 1, wrong length) is dropped. */
	if (len != DISC_INFO_REQUEST_LEN || req[0] != INFO_TYPE_REQUEST || req[1] != 0 ||
	    get_le32(req + 4) != DISC_INFO_REQUEST_LEN)
		return 0;
	memset(out, 0, DISC_INFO_REPLY_LEN);        /* zero = empty server slots, name, password (R010) */
	out[0] = INFO_TYPE_RESPONSE;
	out[1] = 0;
	put_le16(out + 2, (*seq)++);                /* own counter */
	put_le32(out + 4, DISC_INFO_REPLY_LEN);
	pl[P_DEVTYPE] = INFO_DEVICE_TYPE;
	pl[P_FLAG] = INFO_FLAG;
	memcpy(pl + P_IP, id->ip, 4);
	memcpy(pl + P_MASK, id->netmask, 4);
	memcpy(pl + P_GW, id->gateway, 4);
	memcpy(pl + P_DNS, id->dns, 4);
	memcpy(pl + P_MAC, id->mac, 6);
	/* R009: model + ',' + NUL inside the 16-byte slot, so the model has at most 14 characters. */
	model_len = bounded_len(id->model, P_MODEL_SLOT - 2);
	memcpy(pl + P_MODEL, id->model, model_len);
	pl[P_MODEL + model_len] = ',';
	put_string(pl + P_UID, DISC_UID_SIZE, id->uid);
	return DISC_INFO_REPLY_LEN;
}

void discovery_search_targets(const uint8_t requester_ip[4], uint8_t out[3][4])
{
	memset(out[0], 0xff, 4);                    /* 255.255.255.255 */
	memcpy(out[1], requester_ip, 4);            /* unicast to the requester */
	memcpy(out[2], requester_ip, 3);            /* requester's /24 broadcast */
	out[2][3] = 255;
}

void discovery_test_uid(const uint8_t mac[6], char out[DISC_UID_SIZE])
{
	snprintf(out, DISC_UID_SIZE, "IVVTEST-%02X%02X%02X%02X%02X%02X-000000",
		 mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

int discovery_parse_ipv4(const char *text, uint8_t out[4])
{
	uint8_t tmp[4];

	for (int part = 0; part < 4; part++) {
		unsigned v = 0;
		int digits = 0;

		while (*text >= '0' && *text <= '9') {
			v = v * 10 + (unsigned)(*text++ - '0');
			if (++digits > 3 || v > 255)
				return -1;
		}
		if (digits == 0)
			return -1;
		tmp[part] = (uint8_t)v;
		if (part < 3 && *text++ != '.')
			return -1;
	}
	if (*text != '\0')
		return -1;
	memcpy(out, tmp, 4);
	return 0;
}
