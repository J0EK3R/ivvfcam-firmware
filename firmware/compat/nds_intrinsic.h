/*
 * nds_intrinsic.h - minimal replacement for the vendor toolchain header of the
 * same name (task 112, toolchain note in sdk.lock).
 *
 * The Beken SDK's core_v5.h expects the Andes toolchain to provide the CSR
 * access intrinsics below.  The public xPack GCC does not ship that header, so
 * this file implements exactly the five intrinsics the SDK uses, written from
 * the RISC-V privileged specification (csrr/csrw/csrrw/csrrs/csrrc).
 * The CSR number must be a compile-time constant (immediate operand).
 */
#ifndef IVVFCAM_COMPAT_NDS_INTRINSIC_H
#define IVVFCAM_COMPAT_NDS_INTRINSIC_H

/*
 * CSR numbers the SDK refers to by name.  Standard RISC-V numbers come from the
 * privileged specification; the 0x7xx/0x8xx/0xFxx ones are the AndeStar V5
 * custom CSRs (cache control and configuration), taken from the public
 * AndeStar V5 architecture manual.
 */
#define NDS_USTATUS      0x000   /* user status */
#define NDS_UIE          0x004   /* user interrupt enable */
#define NDS_UTVEC        0x005   /* user trap vector */
#define NDS_USCRATCH     0x040   /* user scratch */
#define NDS_UTVAL        0x043   /* user trap value */
#define NDS_MSTATUS      0x300   /* machine status */
#define NDS_MIE          0x304   /* machine interrupt enable */
#define NDS_PMPCFG0      0x3A0
#define NDS_PMPCFG1      0x3A1
#define NDS_PMPCFG2      0x3A2
#define NDS_PMPCFG3      0x3A3
#define NDS_MCACHE_CTL   0x7CA   /* Andes cache control */
#define NDS_MMISC_CTL    0x7D0   /* Andes misc control */
#define NDS_UDCAUSE      0x809   /* Andes detailed trap cause */
#define NDS_UCCTLBEGINADDR 0x80B /* Andes cache control begin address */
#define NDS_UCCTLCOMMAND 0x80C   /* Andes cache control command */
#define NDS_ICM_CFG      0xFC0   /* Andes I-cache/memory config */
#define NDS_DCM_CFG      0xFC1   /* Andes D-cache/memory config */
#define NDS_MMSC_CFG     0xFC2   /* Andes misc. feature config */
#define NDS_PMPADDR0    0x3B0
#define NDS_PMPADDR1    0x3B1
#define NDS_PMPADDR2    0x3B2
#define NDS_PMPADDR3    0x3B3
#define NDS_PMPADDR4    0x3B4
#define NDS_PMPADDR5    0x3B5
#define NDS_PMPADDR6    0x3B6
#define NDS_PMPADDR7    0x3B7
#define NDS_PMPADDR8    0x3B8
#define NDS_PMPADDR9    0x3B9
#define NDS_PMPADDR10    0x3BA
#define NDS_PMPADDR11    0x3BB
#define NDS_PMPADDR12    0x3BC
#define NDS_PMPADDR13    0x3BD
#define NDS_PMPADDR14    0x3BE
#define NDS_PMPADDR15    0x3BF

/* Read a CSR: csrr rd, csr. */
#define __nds__csrr(csr) ({                                                   \
	unsigned long __v;                                                    \
	__asm__ volatile("csrr %0, %1" : "=r"(__v) : "i"(csr) : "memory");    \
	__v; })

/* Write a CSR: csrw csr, val. */
#define __nds__csrw(val, csr)                                                 \
	__asm__ volatile("csrw %0, %1" : : "i"(csr), "r"((unsigned long)(val)) : "memory")

/* Swap a CSR, returns the old value: csrrw rd, csr, val. */
#define __nds__csrrw(val, csr) ({                                             \
	unsigned long __v;                                                    \
	__asm__ volatile("csrrw %0, %1, %2" : "=r"(__v)                       \
			 : "i"(csr), "r"((unsigned long)(val)) : "memory");   \
	__v; })

/* Set bits in a CSR, returns the old value: csrrs rd, csr, bits. */
#define __nds__csrrs(bit, csr) ({                                             \
	unsigned long __v;                                                    \
	__asm__ volatile("csrrs %0, %1, %2" : "=r"(__v)                       \
			 : "i"(csr), "r"((unsigned long)(bit)) : "memory");   \
	__v; })

/* Clear bits in a CSR, returns the old value: csrrc rd, csr, bits. */
#define __nds__csrrc(bit, csr) ({                                             \
	unsigned long __v;                                                    \
	__asm__ volatile("csrrc %0, %1, %2" : "=r"(__v)                       \
			 : "i"(csr), "r"((unsigned long)(bit)) : "memory");   \
	__v; })

#endif /* IVVFCAM_COMPAT_NDS_INTRINSIC_H */
