#!/usr/bin/env bash
#
# check-cleanroom.sh - clean-room firewall gate for the iVVFCam-Firmware repo.
#
# Fails (non-zero exit) if the tracked content contains:
#   * analysis-provenance words (package/app analysis, RE tooling, decompilation,
#     "verified against ...", "static analysis", "reverse engineer");
#   * firmware code/symbol references (FUN_ symbols, "vaddr", firmware code or
#     SRAM address literals such as 0x0004xxxx / 0x3006xxxx / 0x12bxxx);
#   * the older vendor camera name anywhere except the single labelled HTTP
#     User-Agent wire constant;
#   * forbidden binary files (firmware images, packages, disassembly artefacts),
#     or images outside docs/hardware/img/.
#
# Run from the repository root:  bash tools/check-cleanroom.sh
# Requires: git, grep. No network, reads tracked files only.

set -u
cd "$(git rev-parse --show-toplevel)" || exit 2

fail=0
note() { echo "FAIL: $1"; fail=1; }

# Text files to scan (tracked, excluding this script and the LICENSE texts,
# which legitimately contain some of the words below).
mapfile -t TEXT < <(git ls-files '*.md' '*.txt' '*.hex' | grep -v '^LICENSE$')

# The policy documents (CLEANROOM.md, CONTRIBUTING.md) must *name* the forbidden
# vocabulary in order to prohibit it, so they are exempt from the provenance
# vocabulary scan only (not from the address/symbol/old-name/binary checks).
mapfile -t CONTENT < <(printf '%s\n' "${TEXT[@]}" | grep -vxE 'CLEANROOM.md|CONTRIBUTING.md')

scan() { # scan <files-array-name> <regex> <message>  (case-insensitive)
  local -n arr="$1"; local re="$2" msg="$3" hits
  hits=$(grep -n -I -iE "$re" "${arr[@]}" 2>/dev/null | grep -v 'tools/check-cleanroom.sh')
  if [ -n "$hits" ]; then note "$msg"; echo "$hits" | sed 's/^/    /'; fi
}

# 1) Analysis-provenance vocabulary (must never appear in content pages).
#    Stems match their inflections (decompil -> decompile/decompiled/...).
scan CONTENT '\b(apk|xapk|jadx|ghidra)\b|ida pro|decompil|disassembl' \
     'analysis/reverse-engineering tooling term found'
scan CONTENT 'verified against|static analysis|reverse[- ]?engineer|pseudocode' \
     'analysis-provenance phrase found'
scan CONTENT 'analy[sz]' \
     'analysis/analyse/analysed term found (use "reference"/"tested" instead)'

# 2) Firmware code/symbol references (checked everywhere).
scan TEXT '\bFUN_[0-9a-f]+' 'decompiler symbol (FUN_...) found'
scan TEXT '\bvaddr\b' 'firmware virtual-address reference (vaddr) found'
scan TEXT '0x0004[0-9a-f]{2,}' 'firmware code-address literal (0x0004xxxx) found'
scan TEXT '0x3006[0-9a-f]{3,}' 'firmware SRAM-address literal (0x3006xxxx) found'
scan TEXT '0x12b[0-9a-f]{3,}'  'firmware dispatch-table address literal found'

# 3) Older vendor camera name - allowed ONLY on a line that also marks it as the
#    User-Agent wire constant. Report any other occurrence.
#    The pattern is built as a per-character class so the literal older name never
#    appears in this file (keeping the single permitted occurrence to the
#    User-Agent wire constant only).
oldname_re='[i][w][f][c][a][m]'
oldname=$(grep -n -I -iE "$oldname_re" "${TEXT[@]}" 2>/dev/null \
          | grep -viE 'user-agent|wire constant')
if [ -n "$oldname" ]; then
  note 'older vendor name outside the permitted User-Agent wire constant'
  echo "$oldname" | sed 's/^/    /'
fi

# 4) Forbidden binary files.
bins=$(git ls-files '*.bin' '*.rbl' '*.elf' '*.img' '*.apk' '*.xapk' '*.aab' \
       '*.pcap' '*.pcapng' '*.gpr' '*.idb' '*.i64' 2>/dev/null)
if [ -n "$bins" ]; then note 'forbidden binary file tracked'; echo "$bins" | sed 's/^/    /'; fi

# 5) Images must live only under docs/hardware/img/ and be .jpg or .png.
stray=$(git ls-files '*.jpg' '*.jpeg' '*.png' '*.gif' '*.webp' 2>/dev/null \
        | grep -vE '^docs/hardware/img/.*\.(jpg|png)$')
if [ -n "$stray" ]; then note 'image outside docs/hardware/img/ or not .jpg/.png'; echo "$stray" | sed 's/^/    /'; fi

if [ "$fail" -eq 0 ]; then
  echo "check-cleanroom: OK"
else
  echo "check-cleanroom: FAILED"
fi
exit "$fail"
