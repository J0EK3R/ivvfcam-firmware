/*
 * test_wifi_txt.c - host tests for the wifi.txt parser (SPEC-009 section 1, R002..R005).
 */
#include <string.h>

#include "check.h"
#include "wifi_txt.h"

/* Parse a C string literal (its bytes, without the NUL). */
static wifi_txt_result_t parse(const char *text, wifi_txt_t *out)
{
	return wifi_txt_parse((const uint8_t *)text, strlen(text), out);
}

static void test_basic_lf_and_crlf(void)
{
	wifi_txt_t c;

	CHECK(parse("wifi:HomeNet\npwd:secret123\n", &c) == WIFI_TXT_OK);
	CHECK(strcmp(c.ssid, "HomeNet") == 0 && strcmp(c.pwd, "secret123") == 0);
	CHECK(parse("wifi:HomeNet\r\npwd:secret123\r\n", &c) == WIFI_TXT_OK);   /* CRLF */
	CHECK(strcmp(c.ssid, "HomeNet") == 0 && strcmp(c.pwd, "secret123") == 0);
	CHECK(parse("wifi:HomeNet\npwd:secret123", &c) == WIFI_TXT_OK);         /* no final EOL */
	CHECK(strcmp(c.pwd, "secret123") == 0);
}

static void test_spaces_are_significant(void)
{
	wifi_txt_t c;

	/* R003: no leading trim, trailing spaces (0x20) are kept. */
	CHECK(parse("wifi: my net  \r\npwd: pw \r\n", &c) == WIFI_TXT_OK);
	CHECK(strcmp(c.ssid, " my net  ") == 0);
	CHECK(strcmp(c.pwd, " pw ") == 0);
}

static void test_trailing_control_and_high_bytes_trimmed(void)
{
	wifi_txt_t c;
	const uint8_t f[] = "wifi:abc\x01\x1f\xfe\xff\npwd:xyz\x09\x0d\n";

	CHECK(wifi_txt_parse(f, sizeof(f) - 1, &c) == WIFI_TXT_OK);
	CHECK(strcmp(c.ssid, "abc") == 0 && strcmp(c.pwd, "xyz") == 0);
	/* 0xFD is still a value byte (VCHAR-SP is 0x20..0xFD). */
	const uint8_t g[] = "wifi:a\xfd\npwd:b\n";
	CHECK(wifi_txt_parse(g, sizeof(g) - 1, &c) == WIFI_TXT_OK);
	CHECK(strlen(c.ssid) == 2 && (uint8_t)c.ssid[1] == 0xfd);
}

static void test_empty_password_ok_empty_ssid_rejected(void)
{
	wifi_txt_t c;

	CHECK(parse("wifi:Open\npwd:\n", &c) == WIFI_TXT_OK);             /* R004 */
	CHECK(c.pwd[0] == '\0');
	CHECK(parse("wifi:\npwd:abc\n", &c) == WIFI_TXT_EMPTY_SSID);
	CHECK(c.ssid[0] == '\0' && c.pwd[0] == '\0');
	CHECK(parse("wifi:\r\npwd:\r\n", &c) == WIFI_TXT_EMPTY_SSID);
}

static void test_template_means_no_config(void)
{
	wifi_txt_t c;

	CHECK(parse("wifi:MY-WIFI\r\npwd:WF-PWD\r\n", &c) == WIFI_TXT_TEMPLATE);   /* R005.1 */
	CHECK(parse("wifi:MY-WIFI\r\npwd:other\r\n", &c) == WIFI_TXT_OK);          /* only the pair counts */
	CHECK(parse("wifi:other\r\npwd:WF-PWD\r\n", &c) == WIFI_TXT_OK);
}

static void test_pwd_before_wifi_is_missing(void)
{
	wifi_txt_t c;

	CHECK(parse("pwd:abc\nwifi:Net\n", &c) == WIFI_TXT_MISSING_KEY);          /* R002 */
	CHECK(c.ssid[0] == '\0');                                                  /* nothing leaks */
	CHECK(parse("pwd:abc\nwifi:Net\npwd:def\n", &c) == WIFI_TXT_OK);          /* later pwd counts */
	CHECK(strcmp(c.pwd, "def") == 0);
}

static void test_missing_keys_and_case(void)
{
	wifi_txt_t c;

	CHECK(parse("", &c) == WIFI_TXT_MISSING_KEY);
	CHECK(parse("wifi:Net\n", &c) == WIFI_TXT_MISSING_KEY);                   /* no pwd: */
	CHECK(parse("pwd:abc\n", &c) == WIFI_TXT_MISSING_KEY);                    /* no wifi: */
	CHECK(parse("WIFI:Net\nPWD:abc\n", &c) == WIFI_TXT_MISSING_KEY);          /* R002 lowercase only */
	CHECK(parse(" wifi:Net\npwd:abc\n", &c) == WIFI_TXT_MISSING_KEY);         /* no leading trim */
}

static void test_other_lines_ignored(void)
{
	wifi_txt_t c;

	CHECK(parse("# comment\nfoo:bar\nwifi:Net\nmisc\npwd:abc\ntrailer\n", &c) == WIFI_TXT_OK);
	CHECK(strcmp(c.ssid, "Net") == 0 && strcmp(c.pwd, "abc") == 0);
}

static void test_limits_and_nul(void)
{
	wifi_txt_t c;
	char big[400];
	const uint8_t nul[] = "wifi:a\0b\npwd:x\n";

	/* 32-byte SSID fits, 33 does not; 63-byte password fits, 64 does not. */
	memset(big, 0, sizeof(big));
	strcpy(big, "wifi:");
	memset(big + 5, 'a', 32);
	strcat(big, "\npwd:");
	memset(big + strlen(big), 'p', 63);
	strcat(big, "\n");
	CHECK(parse(big, &c) == WIFI_TXT_OK && strlen(c.ssid) == 32 && strlen(c.pwd) == 63);
	memset(big, 0, sizeof(big));
	strcpy(big, "wifi:");
	memset(big + 5, 'a', 33);
	strcat(big, "\npwd:x\n");
	CHECK(parse(big, &c) == WIFI_TXT_TOO_LONG);
	memset(big, 0, sizeof(big));
	strcpy(big, "wifi:a\npwd:");
	memset(big + strlen(big), 'p', 64);
	CHECK(parse(big, &c) == WIFI_TXT_TOO_LONG);
	CHECK(wifi_txt_parse(nul, sizeof(nul) - 1, &c) == WIFI_TXT_BAD_CHARS);
	CHECK(c.ssid[0] == '\0');
}

int main(void)
{
	test_basic_lf_and_crlf();
	test_spaces_are_significant();
	test_trailing_control_and_high_bytes_trimmed();
	test_empty_password_ok_empty_ssid_rejected();
	test_template_means_no_config();
	test_pwd_before_wifi_is_missing();
	test_missing_keys_and_case();
	test_other_lines_ignored();
	test_limits_and_nul();
	CHECK(strcmp(wifi_txt_result_name(WIFI_TXT_OK), "ok") == 0);
	return tests_done("test_wifi_txt");
}
