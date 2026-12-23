#!/usr/bin/env bash
#
# build.sh - end-to-end build of the iVVFCam firmware images.
#
# Usage: build.sh [hello|net|all] [--clean] [--repro]
#   hello    image A: UART banner + 1 Hz heartbeat (primary deliverable)
#   net      image B: A + SD wifi.txt + Wi-Fi STA + discovery responders
#   all      both (default)
#   --clean  remove the SDK build directory and out/<image> first
#   --repro  build every image twice in separate directories and compare raw.bin
#
# The SD package is deliberately NOT written as upk/upd_pk0.bin: the stock updater applies any
# such file as is.  Only the user renames it (runbook step E2) after the safety checks.
#
# Pipeline per image (task 112 plan, section 6 step 8):
#   host tests -> version header -> stage project into the SDK checkout -> SDK build
#   -> collect raw.bin / elf / map -> wired image (make-wired.py, asserts own CRC blocks ==
#   SDK blocks) -> SD packages (pack-rbl.py, verified) -> flash-layout / BUILDINFO
#   -> SHA256SUMS -> check-image.py (writes CHECK.txt; any failure fails the build).
#
# All artefacts go to firmware/out/ (git-ignored, never committed).  The SDK build tree lives
# outside the repository (~/sdk/build-ivvfcam).  Nothing is fetched from the network here.

set -euo pipefail

FW="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$FW/.." && pwd)"
LOCK="$FW/sdk.lock"
OUT="$FW/out"
VERSION="0.1.0"                       # keep equal to IVVFCAM_VERSION in src/version/version.h

# lock KEY -> value from sdk.lock with "~" expanded (sed, never sourced).
lock() {
  local v
  v="$(sed -n "s/^$1[[:space:]]*=[[:space:]]*\([^#]*[^#[:space:]]\).*/\1/p" "$LOCK" | head -n1)"
  echo "${v/#\~/$HOME}"
}

die() { echo "build.sh: $*" >&2; exit 1; }

# ---------------------------------------------------------------- arguments
IMAGES=(); CLEAN=0; REPRO=0
for a in "$@"; do
  case "$a" in
    hello|net) IMAGES+=("$a") ;;
    all) IMAGES=(hello net) ;;
    --clean) CLEAN=1 ;;
    --repro) REPRO=1 ;;
    *) die "unknown argument $a (usage: build.sh [hello|net|all] [--clean] [--repro])" ;;
  esac
done
[ ${#IMAGES[@]} -gt 0 ] || IMAGES=(hello net)

# ---------------------------------------------------------------- environment
bash "$FW/tools/setup-sdk.sh" --check || die "SDK/toolchain missing: run bash firmware/tools/setup-sdk.sh"
SDK="$(lock sdk_checkout)"; SDK_SHA="$(lock sdk_sha)"
SHIM="$(lock toolchain_shim)"; TC_DIR="$(lock toolchain_dir)"; VENV="$(lock sdk_venv)"
SOC="$(lock sdk_target)"
BUILD_ROOT="$HOME/sdk/build-ivvfcam"
[ "$(git -C "$SDK" rev-parse HEAD)" = "$SDK_SHA" ] || die "SDK HEAD differs from the pin in sdk.lock"

# Tracked files of the SDK checkout must be untouched except the one table the SDK's own
# build tool rewrites (generated file list); anything else means somebody edited the SDK.
dirty="$(git -C "$SDK" diff --name-only | grep -v '^tools/build_tools/part_table_tools/config/gen_files_list.txt$' || true)"
[ -z "$dirty" ] || die "SDK checkout has edited tracked files: $dirty"

# Reproducible build inputs: time stamps derive from the commit, never from the clock.
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git -C "$REPO" log -1 --format=%ct)}"
export IVVFCAM_BUILD_DATE="$(date -u -d "@$SOURCE_DATE_EPOCH" '+%b %e %Y')"   # like __DATE__
export IVVFCAM_BUILD_TIME="$(date -u -d "@$SOURCE_DATE_EPOCH" '+%H:%M:%S')"   # like __TIME__
GIT_DESC="$(git -C "$REPO" describe --always --dirty --abbrev=10 2>/dev/null || echo unknown)"
# --dirty only looks at tracked files; the out/ tree is git-ignored, so it never makes it dirty.

export PATH="$VENV/bin:$(lock host_cmake_dir):$(lock host_ninja_dir):$PATH"
export IVVFCAM_FW_DIR="$FW"

# ---------------------------------------------------------------- host tests
echo "== host tests"
if ! tlog="$(python3 -I -B -m unittest discover -s "$FW/tools/tests" 2>&1)"; then
  echo "$tlog" >&2; die "python host tests failed"
fi
if [ -f "$FW/tests/Makefile" ]; then make -C "$FW/tests" >/dev/null || die "C host tests failed"; fi
bash "$REPO/tools/check-cleanroom.sh" >/dev/null || die "cleanroom check failed"

# ---------------------------------------------------------------- one image
# write_sums IMG ODIR : (re)write ODIR/SHA256SUMS over every deliverable.
write_sums() {
  local img="$1" odir="$2"
  ( cd "$odir" && sha256sum raw.bin app.elf app.map "ivvfcam-$img-$VERSION-flash-0x011000.bin" \
      "ivvfcam-$img-$VERSION-sd.bin" "ivvfcam-$img-$VERSION-canonical.bin" \
      flash-layout.txt BUILDINFO.txt buildcfg/partitions.csv buildcfg/vnd_flash_new.c \
      buildcfg/sdkconfig > SHA256SUMS )
}

# build_image NAME BUILD_DIR OUT_DIR : SDK build + collect + pack + check for one image.
build_image() {
  local img="$1" bdir="$2" odir="$3"
  local proj="ivvfcam_$img" gen="$bdir.gen"
  local sdkproj="$SDK/projects/$proj" bk="$bdir/$SOC"

  echo "== $img: stage project"
  rm -rf "$sdkproj" "$bdir" "$gen"
  mkdir -p "$gen" "$(dirname "$bdir")"
  cp -r "$FW/app/$img" "$sdkproj"
  for c in "$SOC" "${SOC}_cp1"; do
    # Host specific toolchain location, appended to the staged copy only.
    echo "CONFIG_TOOLCHAIN_PATH=\"$SHIM/bin\"" >> "$sdkproj/config/$c/config"
  done
  # Own partition table (SPEC-010 section 1, no easyflash split): the SDK prefers a project file.
  cp "$FW/app/common/partitions.csv" "$sdkproj/config/$SOC/${SOC}_partitions.csv"
  printf '#define IVVFCAM_GIT_DESC "%s"\n' "$GIT_DESC" > "$gen/ivvfcam_version_gen.h"
  export IVVFCAM_GEN_DIR="$gen"

  echo "== $img: SDK build ($bdir)"
  # APP_VERSION=test is the SDK's documented switch that skips only the comparison of the
  # toolchain version string with the prebuilt libraries (see sdk.lock note3).
  ( cd "$SDK" && make APP_VERSION=test "$SOC" PROJECT=app PROJECT_DIR="projects/$proj" \
      BUILD_DIR="$(realpath -m --relative-to="$SDK" "$bdir")" ) > "$bdir.log" 2>&1 \
    || { tail -n 40 "$bdir.log" >&2; die "SDK build of $img failed (log: $bdir.log)"; }
  rm -rf "$sdkproj"                     # keep the SDK checkout free of our project

  echo "== $img: collect"
  rm -rf "$odir"; mkdir -p "$odir/buildcfg"
  cp "$bk/app.bin" "$odir/raw.bin"
  cp "$bk/app.elf" "$odir/app.elf"
  cp "$bk/app.map" "$odir/app.map"
  cp "$bk/sdkconfig" "$odir/buildcfg/sdkconfig"
  cp "$FW/app/common/partitions.csv" "$odir/buildcfg/partitions.csv"
  cp "$SDK/tools/build_tools/part_table_tools/tempFiles/vnd_flash_new.c" "$odir/buildcfg/vnd_flash_new.c"
  cp "$FW/src/platform/guard_symbols.txt" "$odir/buildcfg/guard_symbols.txt"
  # objdump listing used by check-image.py for the flash-write reachability scan.
  "$SHIM/bin/riscv32-elf-objdump" -d "$odir/app.elf" > "$odir/buildcfg/app.lst"

  echo "== $img: wired image + SD packages"
  local flash="$odir/ivvfcam-$img-$VERSION-flash-0x011000.bin"
  python3 -I -B "$FW/tools/make-wired.py" "$odir/raw.bin" "$bk/all-app.bin" "$flash" \
      "$odir/flash-layout.txt" --image "$img"
  python3 -I -B "$FW/tools/pack-rbl.py" pack "$odir/raw.bin" "$odir/ivvfcam-$img-$VERSION-sd.bin" \
      --sd --cpu0-only --name app --version 2 --timestamp "$SOURCE_DATE_EPOCH"
  python3 -I -B "$FW/tools/pack-rbl.py" pack "$odir/raw.bin" "$odir/ivvfcam-$img-$VERSION-canonical.bin" \
      --canonical --cpu0-only --name app --version 2 --timestamp "$SOURCE_DATE_EPOCH"
  python3 -I -B "$FW/tools/pack-rbl.py" verify "$odir/ivvfcam-$img-$VERSION-sd.bin" >/dev/null
  python3 -I -B "$FW/tools/pack-rbl.py" verify "$odir/ivvfcam-$img-$VERSION-canonical.bin" >/dev/null

  cat > "$odir/BUILDINFO.txt" <<EOF
image            = $img
version          = $VERSION
git              = $GIT_DESC
source_date_epoch= $SOURCE_DATE_EPOCH
sdk              = $(lock sdk_tag) $SDK_SHA
toolchain        = $(lock toolchain_name) $(lock toolchain_version) (via shim, see sdk.lock)
raw_size         = $(stat -c %s "$odir/raw.bin")
wired_size       = $(stat -c %s "$flash")
sd_package_size  = $(stat -c %s "$odir/ivvfcam-$img-$VERSION-sd.bin")
EOF
  write_sums "$img" "$odir"

  echo "== $img: check-image"
  python3 -I -B "$FW/tools/check-image.py" "$odir" --image "$img" --tools-dir "$SHIM/bin"
}

# ---------------------------------------------------------------- driver
for img in "${IMAGES[@]}"; do
  [ -d "$FW/app/$img" ] || die "image $img has no project at firmware/app/$img"
  if [ "$CLEAN" = 1 ]; then rm -rf "$BUILD_ROOT/$img" "$BUILD_ROOT/$img.gen" "$OUT/$img"; fi
  mkdir -p "$OUT"
  build_image "$img" "$BUILD_ROOT/$img" "$OUT/$img"
  if [ "$REPRO" = 1 ]; then
    echo "== $img: reproducibility build"
    build_image "$img" "$BUILD_ROOT/$img-repro" "$OUT/$img-repro"
    if cmp -s "$OUT/$img/raw.bin" "$OUT/$img-repro/raw.bin"; then
      echo "REPRO OK $img: raw.bin identical ($(sha256sum "$OUT/$img/raw.bin" | cut -c1-16))"
      echo "reproducible     = yes (two builds in different directories, identical raw.bin)" >> "$OUT/$img/BUILDINFO.txt"
    else
      echo "REPRO DIFF $img: raw.bin differs between two builds" >&2
      echo "reproducible     = NO (raw.bin differs between two builds)" >> "$OUT/$img/BUILDINFO.txt"
      cmp -l "$OUT/$img/raw.bin" "$OUT/$img-repro/raw.bin" | wc -l | sed 's/^/differing bytes: /' >&2
    fi
    rm -rf "$OUT/$img-repro" "$BUILD_ROOT/$img-repro" "$BUILD_ROOT/$img-repro.gen" "$BUILD_ROOT/$img-repro.log"
    write_sums "$img" "$OUT/$img"           # BUILDINFO.txt changed: refresh sums and CHECK.txt
    python3 -I -B "$FW/tools/check-image.py" "$OUT/$img" --image "$img" --tools-dir "$SHIM/bin" >/dev/null
  fi
done
# Top-level list: every image's own sums with the image directory prefixed.
( cd "$OUT" && for d in */; do
    d="${d%/}"; [ -f "$d/SHA256SUMS" ] || continue
    ( cd "$d" && sha256sum -c SHA256SUMS >/dev/null ) || die "$d: SHA256SUMS does not match"
    sed "s#  #  $d/#" "$d/SHA256SUMS"
  done > SHA256SUMS )
echo "== done: $(printf '%s ' "${IMAGES[@]}")- artefacts in $OUT"
