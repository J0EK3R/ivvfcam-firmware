/*
 * memcpy_ss.c - replacement for the vendor libc's optimised memcpy.
 *
 * The SDK's bk7256 link options contain "--defsym memcpy=memcpy_ss", which
 * expects the Andes toolchain's libc to export memcpy_ss.  The public xPack
 * toolchain does not, so this file provides it.  Written from the C standard
 * semantics: forward copy, word-wise when both pointers are 4-byte aligned
 * (the core is built with -mstrict-align, so unaligned word access is not
 * allowed), byte-wise otherwise.
 */
#include <stddef.h>
#include <stdint.h>

/* Copy n bytes from src to dst (regions must not overlap); returns dst. */
void *memcpy_ss(void *dst, const void *src, size_t n)
{
	unsigned char *d = (unsigned char *)dst;
	const unsigned char *s = (const unsigned char *)src;

	/* Fast path: both pointers word aligned, copy 32-bit words. */
	if ((((uintptr_t)d | (uintptr_t)s) & 3u) == 0) {
		uint32_t *dw = (uint32_t *)d;
		const uint32_t *sw = (const uint32_t *)s;
		for (; n >= 4; n -= 4)
			*dw++ = *sw++;
		d = (unsigned char *)dw;
		s = (const unsigned char *)sw;
	}
	/* Tail and unaligned case: plain byte copy. */
	while (n--)
		*d++ = *s++;
	return dst;
}
