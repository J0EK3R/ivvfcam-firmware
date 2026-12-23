/*
 * test_discovery.c - host tests for the UDP 10104 / 17900 responders (SPEC-001).
 *
 * Replies are compared byte for byte with the golden vectors in tests/vectors/ (hex files written
 * independently from the spec by a script) and field by field with the offsets of SPEC-001.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "check.h"
#include "discovery.h"

static const uint8_t SEARCH_REQ[20] = {   /* specs/vectors/search-request.hex */
	0x31, 0x54, 0x45, 0x47, 0x0b, 0x00, 0x0c, 0x00, 0x01, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};

/* The test identity used for the golden vectors. */
static disc_identity_t identity(void)
{
	disc_identity_t id;

	memset(&id, 0, sizeof(id));
	memcpy(id.ip, (uint8_t[]){192, 168, 1, 50}, 4);
	memcpy(id.netmask, (uint8_t[]){255, 255, 255, 0}, 4);
	memcpy(id.gateway, (uint8_t[]){192, 168, 1, 1}, 4);
	memcpy(id.dns, (uint8_t[]){192, 168, 1, 1}, 4);
	memcpy(id.mac, (uint8_t[]){0x02, 0x11, 0x22, 0x33, 0x44, 0x55}, 6);
	discovery_test_uid(id.mac, id.uid);
	strcpy(id.model, "IVVFW-0.1.0");
	id.session_port = 10105;
	return id;
}

/* Read a golden hex file (lines starting with # are comments); returns the byte count. */
static size_t load_hex(const char *name, uint8_t *buf, size_t cap)
{
	char path[256], line[256];
	size_t n = 0;
	FILE *f;

	snprintf(path, sizeof(path), "vectors/%s", name);
	f = fopen(path, "r");
	if (!f) {
		printf("FAIL cannot open %s (run the tests from firmware/tests)\n", path);
		exit(2);
	}
	while (fgets(line, sizeof(line), f)) {
		char *p = line;
		if (line[0] == '#')
			continue;
		while (*p) {
			char *end;
			unsigned long v = strtoul(p, &end, 16);
			if (end == p)
				break;
			if (n < cap)
				buf[n++] = (uint8_t)v;
			p = end;
		}
	}
	fclose(f);
	return n;
}

static void test_test_uid(void)
{
	char uid[DISC_UID_SIZE];
	const uint8_t mac[6] = {0xab, 0xcd, 0xef, 0x01, 0x23, 0x45};

	discovery_test_uid(mac, uid);
	CHECK(strcmp(uid, "IVVTEST-ABCDEF012345-000000") == 0);
	CHECK(strlen(uid) == 27);
}

static void test_search_golden_and_fields(void)
{
	disc_identity_t id = identity();
	uint8_t out[DISC_SEARCH_REPLY_LEN], gold[128];
	const uint8_t *item = out + 0x10;

	CHECK(discovery_handle_10104(SEARCH_REQ, sizeof(SEARCH_REQ), &id, out) == 76);
	CHECK(load_hex("search-reply.hex", gold, sizeof(gold)) == 76);
	CHECK(memcmp(out, gold, 76) == 0);
	/* Field by field (R003, R005, R006). */
	CHECK(memcmp(out, "1TEG", 4) == 0);
	CHECK(out[4] == 0x0c && out[5] == 0 && out[6] == 0x44 && out[7] == 0);
	CHECK(out[12] == 1 && out[13] == 0);                              /* item count */
	CHECK(item[0] == 0x00 && item[1] == 0x02);                        /* version 0x200 LE */
	for (int i = 4; i < 0x12; i++)
		CHECK(item[i] == 0);                                      /* server ids, public ip/port */
	CHECK(item[0x12] == 0x27 && item[0x13] == 0x79);                  /* 10105 big endian */
	CHECK(memcmp(item + 0x14, id.ip, 4) == 0);
	CHECK(strcmp((const char *)item + 0x18, id.uid) == 0);
	CHECK(item[0x38] == 0 && item[0x39] == 0);
	CHECK(item[0x3a] == 1 && item[0x3b] == 0);                        /* hash level, no extension */
}

static void test_search_rejects_bad_requests(void)
{
	disc_identity_t id = identity();
	uint8_t out[DISC_SEARCH_REPLY_LEN], req[24];

	memcpy(req, SEARCH_REQ, 20);
	CHECK(discovery_handle_10104(req, 19, &id, out) == 0);            /* too short */
	memset(req + 20, 0, 4);
	CHECK(discovery_handle_10104(req, 24, &id, out) == 0);            /* too long */
	req[0] = '2';
	CHECK(discovery_handle_10104(req, 20, &id, out) == 0);            /* wrong magic */
	memcpy(req, SEARCH_REQ, 20);
	req[4] = 0x0c;
	CHECK(discovery_handle_10104(req, 20, &id, out) == 0);            /* a reply is not a request */
	memcpy(req, SEARCH_REQ, 20);
	req[6] = 0x0d;
	CHECK(discovery_handle_10104(req, 20, &id, out) == 0);            /* wrong payload length */
	CHECK(discovery_handle_10104(SEARCH_REQ, 20, &id, out) == 76);    /* control: still works */
}

static void test_search_targets(void)
{
	uint8_t t[3][4];

	discovery_search_targets((uint8_t[]){10, 1, 2, 77}, t);
	CHECK(memcmp(t[0], (uint8_t[]){255, 255, 255, 255}, 4) == 0);
	CHECK(memcmp(t[1], (uint8_t[]){10, 1, 2, 77}, 4) == 0);
	CHECK(memcmp(t[2], (uint8_t[]){10, 1, 2, 255}, 4) == 0);
}

static void test_info_golden_and_fields(void)
{
	disc_identity_t id = identity();
	uint8_t out[DISC_INFO_REPLY_LEN], gold[300], req[8] = {0, 0, 0x34, 0x12, 8, 0, 0, 0};
	uint16_t seq = 0;
	const uint8_t *pl = out + 8;

	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 240);
	CHECK(load_hex("info-reply.hex", gold, sizeof(gold)) == 240);
	CHECK(memcmp(out, gold, 240) == 0);
	CHECK(out[0] == 5 && out[1] == 0 && out[2] == 0 && out[3] == 0);  /* own seq 0 */
	CHECK(out[4] == 240 && out[5] == 0 && out[6] == 0 && out[7] == 0);
	CHECK(pl[0x0a] == 0x88 && pl[0x0b] == 1);
	CHECK(memcmp(pl + 0x0c, id.ip, 4) == 0 && memcmp(pl + 0x10, id.netmask, 4) == 0);
	CHECK(memcmp(pl + 0x14, id.gateway, 4) == 0 && memcmp(pl + 0x18, id.dns, 4) == 0);
	CHECK(memcmp(pl + 0x1c, id.mac, 6) == 0);
	CHECK(memcmp(pl + 0x24, "IVVFW-0.1.0,", 12) == 0);                /* model + comma */
	for (int i = 0x30; i < 0x34; i++)
		CHECK(pl[i] == 0);                                        /* rest of the 16 byte slot */
	for (int i = 0x34; i < 0xb4; i++)
		CHECK(pl[i] == 0);                                        /* four empty server slots */
	CHECK(strcmp((const char *)pl + 0xb4, id.uid) == 0);
	CHECK(pl[0xb4 + 31] == 0);                                        /* UID NUL terminated in 32 */
	for (int i = 0xd4; i < 232; i++)
		CHECK(pl[i] == 0);              /* name + PASSWORD field 0xda..0xe7: always zero (R010) */
	CHECK(seq == 1);
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 240);
	CHECK(out[2] == 1 && seq == 2);                                   /* own counter advances */
}

static void test_info_model_limit(void)
{
	disc_identity_t id = identity();
	uint8_t out[DISC_INFO_REPLY_LEN], req[8] = {0, 0, 1, 0, 8, 0, 0, 0};
	uint16_t seq = 0;

	strcpy(id.model, "ABCDEFGHIJKLMN");              /* 14 characters: the maximum */
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 240);
	CHECK(memcmp(out + 8 + 0x24, "ABCDEFGHIJKLMN,", 15) == 0 && out[8 + 0x33] == 0);
	memset(id.model, 'X', 14);
	id.model[14] = 0;                               /* struct limit is 14 + NUL */
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 240);
	CHECK(out[8 + 0x34] == 0);                      /* never spills into the next field */
}

static void test_info_rejects_bad_requests(void)
{
	disc_identity_t id = identity();
	uint8_t out[DISC_INFO_REPLY_LEN];
	uint16_t seq = 0;
	uint8_t good[8] = {0, 0, 7, 0, 8, 0, 0, 0}, req[16];

	memcpy(req, good, 8);
	CHECK(discovery_handle_17900(req, 7, &id, &seq, out) == 0);       /* short */
	memset(req + 8, 0, 8);
	CHECK(discovery_handle_17900(req, 16, &id, &seq, out) == 0);      /* len field 8 != datagram 16 */
	memcpy(req, good, 8);
	req[0] = 3;
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 0);       /* type 3 = provisioning */
	req[0] = 1;
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 0);       /* type 1 */
	req[0] = 5;
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 0);       /* a response is no request */
	memcpy(req, good, 8);
	req[1] = 1;
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 0);       /* sub != 0 */
	memcpy(req, good, 8);
	req[4] = 9;
	CHECK(discovery_handle_17900(req, 8, &id, &seq, out) == 0);       /* len field wrong */
	CHECK(seq == 0);                                                  /* no counter use on drops */
	CHECK(discovery_handle_17900(good, 8, &id, &seq, out) == 240);    /* control */
}

static void test_parse_ipv4(void)
{
	uint8_t ip[4] = {9, 9, 9, 9};

	CHECK(discovery_parse_ipv4("192.168.1.50", ip) == 0 && ip[0] == 192 && ip[1] == 168 && ip[2] == 1 && ip[3] == 50);
	CHECK(discovery_parse_ipv4("0.0.0.0", ip) == 0 && ip[0] == 0);
	CHECK(discovery_parse_ipv4("255.255.255.255", ip) == 0 && ip[3] == 255);
	ip[0] = 7;
	CHECK(discovery_parse_ipv4("1.2.3", ip) == -1);
	CHECK(discovery_parse_ipv4("1.2.3.4.5", ip) == -1);
	CHECK(discovery_parse_ipv4("1.2.3.256", ip) == -1);
	CHECK(discovery_parse_ipv4("1.2.3.", ip) == -1);
	CHECK(discovery_parse_ipv4("a.b.c.d", ip) == -1);
	CHECK(discovery_parse_ipv4("", ip) == -1);
	CHECK(discovery_parse_ipv4("1.2.3.4x", ip) == -1);
	CHECK(discovery_parse_ipv4("1234.1.1.1", ip) == -1);
	CHECK(ip[0] == 7);                              /* failures leave the output untouched */
}

int main(void)
{
	test_parse_ipv4();
	test_test_uid();
	test_search_golden_and_fields();
	test_search_rejects_bad_requests();
	test_search_targets();
	test_info_golden_and_fields();
	test_info_model_limit();
	test_info_rejects_bad_requests();
	return tests_done("test_discovery");
}
