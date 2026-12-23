/*
 * check.h - tiny assertion helpers for the host tests (no framework).
 * CHECK(cond) records a failure and keeps going; tests_done() returns the exit code.
 */
#ifndef IVVFCAM_TEST_CHECK_H
#define IVVFCAM_TEST_CHECK_H

#include <stdio.h>

static int g_checks;
static int g_failures;

#define CHECK(cond)                                                                   \
	do {                                                                          \
		g_checks++;                                                           \
		if (!(cond)) {                                                        \
			g_failures++;                                                 \
			printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);        \
		}                                                                     \
	} while (0)

/* Print the summary and return the process exit code (0 = all passed). */
static int tests_done(const char *name)
{
	printf("%s: %d checks, %d failures\n", name, g_checks, g_failures);
	return g_failures ? 1 : 0;
}

#endif /* IVVFCAM_TEST_CHECK_H */
