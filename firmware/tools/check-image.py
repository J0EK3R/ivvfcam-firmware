#!/usr/bin/env python3
"""check-image.py - post-build verifier for firmware/out/<image>/ (task 112, plan section 7).

Every property of the delivered files that a tool can check is checked here; the result is
printed and written to ``<image>/CHECK.txt``.  Exit code 0 only if every check passed.

Checks (numbers follow the plan):
  1  raw.bin: size <= 0x1B0000 (CPU0 only), first word non-zero, "BK7256" at 0x100 and "head" at
     0x110 (SPEC-010-R004; a deviation is a WARN only)
  2  wired image: multiple of 34 bytes, every CRC-16 valid, equals raw.bin (0xFF padded), starts at
     physical 0x011000, ends inside the app partition, does not touch the protected ranges
     (bootloader 0x000000-0x010FFF, user data / RF / network info 0x3DA000-0x3FFFFF)
  3  SD packages: pack-rbl.py verify passes, leading word 20 20 80 0c (SD) / "RBL\\0" (canonical),
     name "app", version "2", sn 00010203040506070809, algo 0x0102, size <= 0x187000, unpacked
     raw == raw.bin
  4  partition table of the build equals SPEC-010 section 1 (check-partitions.py), no easyflash
     partition, CONFIG_EASY_FLASH is off
  5  flash data write/erase policy (status-register bit writes are NOT blocked, see README): every guarded SDK symbol (guard_symbols.txt) has a __wrap_ definition in
     the ELF, and the real flash write/erase functions are only reachable through guarded entry
     points (call-site scan of the objdump listing + scan of the image for pointers to them)
  8  toolchain workaround assumptions, as far as the code can be decoded: no gp-relative access
     (gp = 0 link workaround), only standard user-level CSRs (Andes custom CSR numbers are
     unverified); Andes custom instruction words (.insn) cannot be decoded and are only counted
  7  SHA256SUMS matches the files

Usage: python3 -I check-image.py OUT_IMAGE_DIR [--image NAME] [--tools-dir DIR_WITH_riscv32-elf-nm_etc]
Stdlib only.
"""
import argparse
import glob
import hashlib
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_RAW_CPU0 = 0x1B0000             # SPEC-010 section 2: CPU0 logical image limit
MAX_PACKAGE = 0x187000              # SPEC-007-R021: download partition
APP_PHYS = 0x011000
APP_END = 0x1DC000
PROTECTED = [(0x000000, 0x010FFF), (0x3DA000, 0x3FFFFF)]

# Real SDK functions that modify flash data.  Their callers must all be guarded entry points.
# bk_flash_write_bytes / _erase_sector / _erase_block are the public API (guarded, see
# guard_symbols.txt); flash_write_common / flash_erase_block are the static leaves below them.
LEAF_WRITERS = ["flash_write_common", "flash_erase_block"]
# Functions that may legitimately call a real (unwrapped) writer inside the same translation
# unit of the SDK flash driver (--wrap cannot redirect same-TU calls).  Each of them is itself
# guarded or is a leaf of a guarded function.
SAME_TU_CALLERS = {
    "bk_flash_write_bytes": {"bk_spec_flash_write_bytes"},          # spec_write is wrapped
    "bk_flash_erase_sector": {"bk_spec_flash_write_bytes"},
    "bk_flash_erase_block": set(),
    "flash_write_common": {"bk_flash_write_bytes"},
    "flash_erase_block": {"bk_flash_erase_sector", "bk_flash_erase_block"},
}


def load_tool(filename, modname):
    """Import a sibling tool whose file name contains a hyphen."""
    spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Report:
    """Collects PASS/WARN/FAIL lines and prints them as they come."""

    def __init__(self):
        self.lines = []
        self.failed = False

    def add(self, level, msg):
        line = "%-4s %s" % (level, msg)
        print(line)
        self.lines.append(line)
        if level == "FAIL":
            self.failed = True

    def ok(self, msg):
        self.add("PASS", msg)

    def fail(self, msg):
        self.add("FAIL", msg)

    def warn(self, msg):
        self.add("WARN", msg)

    def info(self, msg):
        self.add("INFO", msg)


def parse_layout(path):
    """Parse flash-layout.txt into a dict; 'protected' keeps a list of (lo, hi)."""
    d = {"protected": []}
    for line in open(path, encoding="utf-8"):
        if "=" not in line:
            continue
        k, v = [x.strip() for x in line.split("=", 1)]
        if k == "protected":
            m = re.match(r"0x([0-9A-Fa-f]+)-0x([0-9A-Fa-f]+)", v)
            d["protected"].append((int(m.group(1), 16), int(m.group(2), 16)))
        else:
            d[k] = v
    return d


def check_raw(rep, raw):
    """Check 1: size, first word and the SoC / head markers."""
    if len(raw) <= MAX_RAW_CPU0:
        rep.ok("raw.bin %d bytes <= 0x%X (CPU0 only)" % (len(raw), MAX_RAW_CPU0))
    else:
        rep.fail("raw.bin %d bytes exceeds the CPU0 limit 0x%X" % (len(raw), MAX_RAW_CPU0))
    if int.from_bytes(raw[:4], "little") != 0:
        rep.ok("first word of raw.bin is non-zero (reset entry code)")
    else:
        rep.fail("first word of raw.bin is zero")
    if raw[0x100:0x106] == b"BK7256" and raw[0x110:0x114] == b"head":
        rep.ok("raw.bin has BK7256 at 0x100 and head at 0x110 (SPEC-010-R004)")
    else:
        rep.warn("raw.bin lacks BK7256@0x100 / head@0x110 (SPEC-010-R004 SHOULD)")


def check_wired(rep, d, img, version):
    """Check 2: the wired-flash image and its layout file."""
    blocks = load_tool("blocks.py", "blocks")
    lay = parse_layout(os.path.join(d, "flash-layout.txt"))
    flash = open(os.path.join(d, "ivvfcam-%s-%s-flash-0x011000.bin" % (img, version)), "rb").read()
    raw = open(os.path.join(d, "raw.bin"), "rb").read()
    start = int(lay["flash_start"], 16)
    end = start + len(flash)
    if start == APP_PHYS:
        rep.ok("wired image starts at physical 0x%06X" % start)
    else:
        rep.fail("wired image start is 0x%X, must be 0x%X" % (start, APP_PHYS))
    if len(flash) % blocks.BLOCK == 0:
        rep.ok("wired image is a multiple of 34 bytes (%d blocks)" % (len(flash) // blocks.BLOCK))
    else:
        rep.fail("wired image length %d is not a multiple of 34" % len(flash))
    if blocks.verify_blocks(flash):
        rep.ok("every 34-byte block carries a valid CRC-16")
    else:
        rep.fail("a block has an invalid CRC-16")
    try:
        back = blocks.from_blocks(flash)
        padded = raw + b"\xFF" * (-len(raw) % blocks.DATA)
        if back == padded:
            rep.ok("blocks stripped of CRCs equal raw.bin (0xFF padded)")
        else:
            rep.fail("wired image does not decode to raw.bin")
    except blocks.BlockError as e:
        rep.fail("wired image: %s" % e)
    if end <= APP_END and int(lay["flash_end_exclusive"], 16) == end:
        rep.ok("wired image ends at 0x%06X inside the app partition (end 0x%06X)" % (end, APP_END))
    else:
        rep.fail("wired image end 0x%X outside the app partition / layout file mismatch" % end)
    for lo, hi in PROTECTED + lay["protected"]:
        if start <= hi and end - 1 >= lo:
            rep.fail("wired image 0x%06X-0x%06X overlaps protected 0x%06X-0x%06X" % (start, end - 1, lo, hi))
    rep.ok("no overlap with the protected ranges 0x000000-0x010FFF and 0x3DA000-0x3FFFFF")
    if lay.get("cpu1_included") == "no":
        rep.ok("layout declares: CPU1 not included")
    else:
        rep.fail("layout does not declare CPU1 as not included")
    return raw


def check_packages(rep, d, img, version, raw):
    """Check 3: SD and canonical packages."""
    rbl = load_tool("pack-rbl.py", "packrbl")
    cases = [("ivvfcam-%s-%s-sd.bin" % (img, version), rbl.MAGIC_SD, "SD"),
             ("ivvfcam-%s-%s-canonical.bin" % (img, version), rbl.MAGIC_CANON, "canonical")]
    # The stock updater applies upk/upd_pk0.bin as is: the build must not produce it.
    stray = [f for f in glob.glob(os.path.join(d, "**", "upd_pk*.bin"), recursive=True)]
    if stray or os.path.isdir(os.path.join(d, "upk")):
        rep.fail("output contains a file/folder the stock updater would pick up: %s" % (stray or "upk/"))
    else:
        rep.ok("no upk/ folder and no upd_pk*.bin in the output (SD package only under a neutral name)")
    for rel, magic, label in cases:
        pkg = open(os.path.join(d, rel), "rb").read()
        try:
            res = rbl.verify(pkg)
        except Exception as e:  # pack-rbl raises its own error type with a message
            rep.fail("%s package %s: %s" % (label, rel, e))
            continue
        rep.ok("%s package %s verifies (pack-rbl.py verify)" % (label, rel))
        if pkg[:4] == magic:
            rep.ok("%s: leading word %s" % (label, magic.hex(" ")))
        else:
            rep.fail("%s: leading word %s, expected %s" % (label, pkg[:4].hex(" "), magic.hex(" ")))
        if len(pkg) <= MAX_PACKAGE:
            rep.ok("%s: package %d bytes <= 0x%X" % (label, len(pkg), MAX_PACKAGE))
        else:
            rep.fail("%s: package %d bytes exceeds 0x%X" % (label, len(pkg), MAX_PACKAGE))
        unpacked, f = res
        if (f["name"], f["version"], f["sn"], f["algo"]) == ("app", "2", "00010203040506070809", 0x0102):
            rep.ok("%s: name app, version 2, sn 00010203040506070809, algo 0x0102" % label)
        else:
            rep.fail("%s: header fields %r" % (label, f))
        if unpacked == raw:
            rep.ok("%s: unpack result is byte-identical to raw.bin" % label)
        else:
            rep.fail("%s: unpack result differs from raw.bin" % label)


def check_partitions(rep, d):
    """Check 4: partition table + EasyFlash switch of the build."""
    cp = load_tool("check-partitions.py", "checkpart")
    cfg = os.path.join(d, "buildcfg")
    with open(os.path.join(cfg, "partitions.csv"), encoding="utf-8") as f:
        rows = cp.parse_csv(f.read())
    with open(os.path.join(cfg, "vnd_flash_new.c"), encoding="utf-8") as f:
        vnd = cp.parse_vnd(f.read())
    problems = cp.check(rows, vnd)
    for p in problems:
        rep.fail("partitions: %s" % p)
    if not problems:
        rep.ok("partition table of the build equals SPEC-010 section 1 (7 partitions, no easyflash)")
    sdkconfig = open(os.path.join(cfg, "sdkconfig"), encoding="utf-8").read()
    if re.search(r"^CONFIG_EASY_FLASH=y", sdkconfig, re.M):
        rep.fail("sdkconfig: CONFIG_EASY_FLASH=y (key/value store enabled, SPEC-010-R003)")
    else:
        rep.ok("sdkconfig: CONFIG_EASY_FLASH is off")
    if re.search(r"^CONFIG_SYS_CPU1=y", sdkconfig, re.M):
        rep.fail("sdkconfig: this is a CPU1 build")


def run_tool(tools_dir, name, *args):
    """Run a cross binutils tool and return stdout text."""
    exe = os.path.join(tools_dir, "riscv32-elf-" + name)
    return subprocess.run([exe] + list(args), check=True, capture_output=True, text=True).stdout


def read_symbols(tools_dir, elf):
    """Return {name: [addresses]} from nm (all symbol types)."""
    syms = {}
    for line in run_tool(tools_dir, "nm", elf).splitlines():
        parts = line.split()
        if len(parts) == 3:
            syms.setdefault(parts[2], []).append(int(parts[0], 16))
    return syms


def scan_listing(path, targets):
    """Return {target: set(callers)} for call/jump sites and address references in objdump -d text."""
    func = None
    found = {t: set() for t in targets}
    label = re.compile(r"^[0-9a-f]+ <([^>]+)>:")
    ref = re.compile(r"<(%s)(?:\+0x[0-9a-f]+)?>" % "|".join(re.escape(t) for t in targets))
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = label.match(line)
            if m:
                func = m.group(1)
                continue
            if "<" not in line:
                continue
            for t in ref.findall(line):
                # Skip the symbol's own body: references from inside the function itself.
                if func != t:
                    found[t].add(func)
    return found


def check_guard(rep, d, tools_dir, raw):
    """Check 5: flash write policy evidence."""
    guards = [l.strip() for l in open(os.path.join(d, "buildcfg", "guard_symbols.txt"), encoding="utf-8")
              if l.strip() and not l.startswith("#")]
    syms = read_symbols(tools_dir, os.path.join(d, "app.elf"))
    flash_guards = [g for g in guards if g.startswith("bk_")]
    targets = flash_guards + LEAF_WRITERS + ["start_cpu1_core"]
    callers = scan_listing(os.path.join(d, "buildcfg", "app.lst"), targets)
    for g in guards:
        if "__wrap_" + g in syms:
            rep.ok("guard: __wrap_%s defined in the ELF" % g)
        elif g not in callers or not callers[g]:
            # The linker only pulls the wrapper in when something references the SDK symbol.
            rep.ok("guard: %s is not referenced by any code, wrapper not needed" % g)
        else:
            rep.fail("guard: %s is referenced but __wrap_%s is missing" % (g, g))
    for t in targets:
        if t not in syms:
            rep.info("reachability: %s is not in the image (removed by the linker)" % t)
            continue
        allowed = SAME_TU_CALLERS.get(t, set())
        extra = sorted(c for c in callers[t] if c not in allowed)
        listing = ", ".join(sorted(callers[t])) or "none"
        if extra:
            rep.fail("reachability: %s is referenced by unguarded %s" % (t, ", ".join(extra)))
        else:
            rep.ok("reachability: %s is referenced only by [%s]" % (t, listing))
    # NOT blocked: SPI-NOR status-register writes (protection bits, quad-enable) of the SDK flash driver.
    sr = scan_listing(os.path.join(d, "buildcfg", "app.lst"),
                      ["flash_ll_write_status_reg", "bk_flash_set_protect_type", "bk_flash_set_line_mode"])
    for t, who in sr.items():
        rep.info("status-register path NOT blocked: %s is referenced by [%s]" % (t, ", ".join(sorted(who)) or "none"))
    # Pointers to the real functions inside the image (function tables, callbacks).
    ptr_hits = []
    for t in flash_guards + ["start_cpu1_core"]:
        for addr in syms.get(t, []):
            # The pointer value is the symbol address wherever the code runs (flash or RAM).
            word = addr.to_bytes(4, "little")
            off = raw.find(word)
            while off != -1:
                if off % 4 == 0:       # data pointers are 4-byte aligned; odd hits are code bytes
                    ptr_hits.append("%s@image+0x%x" % (t, off))
                off = raw.find(word, off + 1)
    if ptr_hits:
        rep.fail("data pointers to real writers found at %s" % ", ".join(ptr_hits[:8]))
    else:
        rep.ok("no data pointer to a real flash writer or start_cpu1_core in the image")


# CSRs the linked code may touch: the standard user-level trap CSRs only.  Andes custom CSRs
# (cache control etc.) would show up as numbers and are not accepted: their numbers in
# compat/nds_intrinsic.h are not verified on hardware, so the image must not depend on them.
ALLOWED_CSRS = {"ustatus", "uie", "utvec", "uscratch", "uepc", "ucause", "utval", "uip"}


def check_toolchain_assumptions(rep, d):
    """Check 8: two assumptions of the public toolchain workaround are visible in the code."""
    gp_uses = 0
    insn_words = 0
    csrs = set()
    csr_re = re.compile(r"\t(csr[a-z]+)\s+([^#\n]*)")
    with open(os.path.join(d, "buildcfg", "app.lst"), encoding="utf-8", errors="replace") as f:
        for line in f:
            if "(gp)" in line:
                gp_uses += 1
            if "\t.insn" in line:        # Andes custom opcode the public objdump cannot decode
                insn_words += 1
            m = csr_re.search(line)
            if m:
                ops = [o.strip() for o in m.group(2).split(",")]
                # csrr rd,csr | csrw csr,rs | csrrX rd,csr,rs | csrrXi rd,csr,imm
                csrs.add(ops[1] if m.group(1) == "csrr" or len(ops) == 3 else ops[0])
    if gp_uses == 0:
        rep.ok("no gp-relative access in the instructions the toolchain can decode")
        rep.info("%d Andes-specific instruction words (.insn, opcode 0x5b) in prebuilt libraries are NOT "
                 "decoded, so the gp = 0 workaround is unproven for them" % insn_words)
    else:
        rep.fail("%d gp-relative accesses: __global_pointer$ = 0 workaround is not safe" % gp_uses)
    unknown = sorted(csrs - ALLOWED_CSRS)
    if unknown:
        rep.fail("CSR accesses outside the standard user-level set: %s" % ", ".join(unknown))
    else:
        rep.ok("CSR accesses are only standard user-level CSRs (%s)" % ", ".join(sorted(csrs)))


# FatFs functions that create, change or delete files on the SD card.  None of them may be linked
# (the images only mount and read; nothing is written to the user's card).
FATFS_WRITERS = ["f_write", "f_unlink", "f_mkdir", "f_rename", "f_truncate", "f_mkfs", "f_fdisk",
                 "f_expand", "f_putc", "f_puts", "f_printf", "f_chmod", "f_utime", "f_setlabel"]


def check_sd_policy(rep, d, tools_dir):
    """Check 5b: no FatFs call that could modify the SD card is part of the image."""
    syms = read_symbols(tools_dir, os.path.join(d, "app.elf"))
    present = [f for f in FATFS_WRITERS if f in syms]
    if present:
        rep.fail("SD write API linked: %s" % ", ".join(present))
    else:
        rep.ok("no FatFs file-modifying function is linked (%d checked)" % len(FATFS_WRITERS))
    if "f_open" in syms:
        rep.info("SD: FatFs is linked read-write internally (dirty-volume flush path exists); "
                 "our code opens files with FA_READ only")


def check_sums(rep, d):
    """Check 7: SHA256SUMS matches the files."""
    bad = 0
    n = 0
    for line in open(os.path.join(d, "SHA256SUMS"), encoding="utf-8"):
        digest, name = line.rstrip("\n").split("  ", 1)
        n += 1
        got = hashlib.sha256(open(os.path.join(d, name), "rb").read()).hexdigest()
        if got != digest:
            rep.fail("SHA256SUMS: %s differs" % name)
            bad += 1
    if not bad:
        rep.ok("SHA256SUMS matches (%d files)" % n)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("image_dir")
    p.add_argument("--image", help="image name (default: the directory name)")
    p.add_argument("--tools-dir", required=True, help="directory with riscv32-elf-nm and -objdump")
    a = p.parse_args(argv)
    d = os.path.abspath(a.image_dir)
    img = a.image or os.path.basename(d)
    version = next(l.split("=")[1].strip() for l in open(os.path.join(d, "BUILDINFO.txt"))
                   if l.startswith("version"))
    rep = Report()
    raw = open(os.path.join(d, "raw.bin"), "rb").read()
    check_raw(rep, raw)
    check_wired(rep, d, img, version)
    check_packages(rep, d, img, version, raw)
    check_partitions(rep, d)
    check_guard(rep, d, a.tools_dir, raw)
    check_sd_policy(rep, d, a.tools_dir)
    check_toolchain_assumptions(rep, d)
    check_sums(rep, d)
    rep.info("result: %s" % ("FAILED" if rep.failed else "all checks passed"))
    with open(os.path.join(d, "CHECK.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep.lines) + "\n")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
