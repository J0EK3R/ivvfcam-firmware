/*
 * wifi_txt.c - parser for 1:/wifi.txt, see wifi_txt.h (SPEC-009 section 1).
 */
#include <string.h>

#include "wifi_txt.h"

#define TEMPLATE_SSID "MY-WIFI"   /* SPEC-009-R005 default template */
#define TEMPLATE_PWD "WF-PWD"

/* One line of the file: [start, start+len) without the LF. */
typedef struct {
	const uint8_t *start;
	size_t len;
} line_t;

/* Cut the next line out of buf at *pos; returns 0 when the buffer is exhausted. */
static int next_line(const uint8_t *buf, size_t len, size_t *pos, line_t *ln)
{
	size_t i;

	if (*pos >= len)
		return 0;
	i = *pos;
	while (i < len && buf[i] != '\n')
		i++;
	ln->start = buf + *pos;
	ln->len = i - *pos;
	*pos = (i < len) ? i + 1 : len;   /* skip the LF itself */
	return 1;
}

/* True if the line begins with the lowercase key (exact, case-sensitive: R002). */
static int has_key(const line_t *ln, const char *key)
{
	size_t k = strlen(key);

	return ln->len >= k && memcmp(ln->start, key, k) == 0;
}

/* Length of the value after the key with trailing bytes <= 0x1F / >= 0xFE removed (R003). */
static size_t value_len(const line_t *ln, size_t key_len)
{
	size_t n = ln->len - key_len;

	while (n > 0) {
		uint8_t c = ln->start[key_len + n - 1];

		if (c <= 0x1F || c >= 0xFE)
			n--;
		else
			break;
	}
	return n;
}

/* Copy a value into dst (capacity max+1); rejects too long values and NUL bytes. */
static wifi_txt_result_t copy_value(const line_t *ln, size_t key_len, char *dst, size_t max)
{
	size_t n = value_len(ln, key_len);

	if (n > max)
		return WIFI_TXT_TOO_LONG;
	if (n > 0 && memchr(ln->start + key_len, 0, n) != NULL)
		return WIFI_TXT_BAD_CHARS;
	memcpy(dst, ln->start + key_len, n);
	dst[n] = '\0';
	return WIFI_TXT_OK;
}

wifi_txt_result_t wifi_txt_parse(const uint8_t *buf, size_t len, wifi_txt_t *out)
{
	line_t ln;
	size_t pos = 0;
	int have_ssid = 0;
	wifi_txt_result_t r;

	memset(out, 0, sizeof(*out));
	/* Pass 1: the first "wifi:" line. */
	while (next_line(buf, len, &pos, &ln)) {
		if (has_key(&ln, "wifi:")) {
			r = copy_value(&ln, 5, out->ssid, WIFI_TXT_SSID_MAX);
			if (r != WIFI_TXT_OK)
				goto fail;
			have_ssid = 1;
			break;
		}
	}
	if (!have_ssid)
		return WIFI_TXT_MISSING_KEY;
	/* Pass 2: the first "pwd:" line AFTER it (R002: an earlier one does not count). */
	while (next_line(buf, len, &pos, &ln)) {
		if (has_key(&ln, "pwd:")) {
			r = copy_value(&ln, 4, out->pwd, WIFI_TXT_PWD_MAX);
			if (r != WIFI_TXT_OK)
				goto fail;
			if (out->ssid[0] == '\0')
				r = WIFI_TXT_EMPTY_SSID;
			else if (strcmp(out->ssid, TEMPLATE_SSID) == 0 && strcmp(out->pwd, TEMPLATE_PWD) == 0)
				r = WIFI_TXT_TEMPLATE;
			else
				return WIFI_TXT_OK;
			goto fail;
		}
	}
	r = WIFI_TXT_MISSING_KEY;
fail:
	memset(out, 0, sizeof(*out));     /* only WIFI_TXT_OK hands out credentials */
	return r;
}

const char *wifi_txt_result_name(wifi_txt_result_t r)
{
	switch (r) {
	case WIFI_TXT_OK: return "ok";
	case WIFI_TXT_TEMPLATE: return "template";
	case WIFI_TXT_EMPTY_SSID: return "empty ssid";
	case WIFI_TXT_MISSING_KEY: return "missing key";
	case WIFI_TXT_TOO_LONG: return "too long";
	case WIFI_TXT_BAD_CHARS: return "bad characters";
	}
	return "?";
}
