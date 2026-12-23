#!/usr/bin/env bash
#
# setup-sdk.sh - install the pinned Beken SDK, toolchain and helper venv OUTSIDE
# the repository (paths and pins come from firmware/sdk.lock).
#
# Usage: setup-sdk.sh [--check] [--record]
#   --check   only verify that everything is installed (exit 1 if not)
#   --record  print the sha256 of a downloaded toolchain archive and continue
#             (use once to fill sdk.lock; normally the pinned sum is enforced)
#
# Idempotent: every step is skipped when its result already exists.
# Network hosts used: github.com only (SDK clone, toolchain release asset).
# The blocked vendor download host is never contacted.

set -euo pipefail

FW="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="$FW/sdk.lock"
MIN_FREE_KB=$((2 * 1024 * 1024))     # abort when less than 2 GB are free

# lock KEY -> value from sdk.lock with "~" expanded (sed, never sourced).
lock() {
  local v
  v="$(sed -n "s/^$1[[:space:]]*=[[:space:]]*\([^#]*[^#[:space:]]\).*/\1/p" "$LOCK" | head -n1)"
  echo "${v/#\~/$HOME}"
}

CHECK=0; RECORD=0
for a in "$@"; do
  case "$a" in
    --check) CHECK=1 ;;
    --record) RECORD=1 ;;
    *) echo "unknown option $a" >&2; exit 2 ;;
  esac
done

SDK="$(lock sdk_checkout)"; SHA="$(lock sdk_sha)"; TAG="$(lock sdk_tag)"
URL="$(lock sdk_repo_url)"; VENV="$(lock sdk_venv)"
TC_DIR="$(lock toolchain_dir)"; TC_URL="$(lock toolchain_url)"; TC_SHA="$(lock toolchain_sha256)"
SHIM="$(lock toolchain_shim)"; CMAKE_DIR="$(lock host_cmake_dir)"; NINJA_DIR="$(lock host_ninja_dir)"

missing=()
[ -f "$SDK/Makefile" ] || missing+=("SDK checkout $SDK")
[ -x "$TC_DIR/bin/riscv-none-elf-gcc" ] || missing+=("toolchain $TC_DIR")
[ -x "$SHIM/bin/riscv32-elf-gcc" ] && [ -f "$SHIM/memcpy_ss.o" ] || missing+=("compiler shim $SHIM")
[ -x "$VENV/bin/python" ] || missing+=("python venv $VENV")
{ command -v cmake >/dev/null || [ -x "$CMAKE_DIR/cmake" ]; } || missing+=("cmake")
{ command -v ninja >/dev/null || [ -x "$NINJA_DIR/ninja" ]; } || missing+=("ninja")

if [ "$CHECK" = 1 ]; then
  if [ ${#missing[@]} -gt 0 ]; then
    printf 'missing: %s\n' "${missing[@]}" >&2
    echo "run: bash firmware/tools/setup-sdk.sh" >&2
    exit 1
  fi
  exit 0
fi

# free_check: stop early instead of filling the disk.
free_check() {
  local kb; kb="$(df -Pk "$HOME" | awk 'NR==2{print $4}')"
  if [ "$kb" -lt "$MIN_FREE_KB" ]; then
    echo "ABORT: only $((kb / 1024)) MB free in \$HOME, need >= 2048 MB" >&2; exit 1
  fi
}

# 1) SDK: shallow clone at the pinned tag, verify the pinned commit.
if [ ! -f "$SDK/Makefile" ]; then
  free_check
  mkdir -p "$(dirname "$SDK")"
  git clone --depth 1 --branch "$TAG" "$URL" "$SDK"
fi
[ "$(git -C "$SDK" rev-parse HEAD)" = "$SHA" ] || { echo "SDK HEAD != pinned $SHA" >&2; exit 1; }

# 2) Toolchain archive: download, verify sha256, unpack, delete archive.
if [ ! -x "$TC_DIR/bin/riscv-none-elf-gcc" ]; then
  free_check
  tmp="$(mktemp -d "$HOME/.ivvfcam-dl.XXXXXX")"
  curl -fsSL -o "$tmp/tc.tar.gz" "$TC_URL"
  got="$(sha256sum "$tmp/tc.tar.gz" | cut -d' ' -f1)"
  if [ "$got" != "$TC_SHA" ]; then
    echo "toolchain sha256: $got (pinned: $TC_SHA)" >&2
    [ "$RECORD" = 1 ] || { rm -rf "$tmp"; echo "ABORT: checksum mismatch (use --record to accept)" >&2; exit 1; }
  fi
  mkdir -p "$tmp/x" && tar -xzf "$tmp/tc.tar.gz" -C "$tmp/x"
  mkdir -p "$(dirname "$TC_DIR")"
  mv "$tmp/x"/* "$TC_DIR"
  rm -rf "$tmp"
fi

# 3) Python venv with the SDK's build-script dependencies.
if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
  # shellcheck disable=SC2046
  "$VENV/bin/pip" install -q click 'setuptools<70' pyyaml pyparsing future
fi

# 4) Compiler shim + compat objects (see tools/shim and firmware/compat).
mkdir -p "$SHIM/bin"
for t in ar nm objcopy objdump readelf size strip ranlib ld as; do
  ln -sf "$TC_DIR/bin/riscv-none-elf-$t" "$SHIM/bin/riscv32-elf-$t"
done
for drv in gcc g++; do
  sed -e "s#@SHIM_DIR@#$SHIM#g" -e "s#@TOOLCHAIN_DIR@#$TC_DIR#g" \
      -e "s#@COMPAT_DIR@#$FW/compat#g" -e "s#@DRIVER@#$drv#g" \
      "$FW/tools/shim/riscv32-elf-gcc.in" > "$SHIM/bin/riscv32-elf-$drv"
  chmod +x "$SHIM/bin/riscv32-elf-$drv"
done
CC="$TC_DIR/bin/riscv-none-elf-gcc -march=rv32imac_zicsr_zifencei -mabi=ilp32 -Os -ffreestanding -fno-builtin"
$CC -mstrict-align -fno-tree-loop-distribute-patterns -c "$FW/compat/memcpy_ss.c" -o "$SHIM/memcpy_ss.o"
$CC -c "$FW/compat/ctype_compat.c" -o "$SHIM/ctype_compat.o"

# 5) Self test and summary.
"$SHIM/bin/riscv32-elf-gcc" --version | head -n1
echo "SDK       : $SDK ($(du -sh "$SDK" | cut -f1))"
echo "toolchain : $TC_DIR ($(du -sh "$TC_DIR" | cut -f1))"
echo "shim      : $SHIM"
echo "venv      : $VENV"
