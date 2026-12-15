#!/usr/bin/env bash
#
# build.sh - PLACEHOLDER build entry point for the iVVFCam firmware.
#
# Intended (future) steps, none of which is implemented yet:
#   1. Read firmware/sdk.lock and check the external SDK checkout and toolchain.
#   2. Invoke the SDK's own build for target bk7256 with our application project.
#   3. Call tools/pack-rbl.py to wrap the application binary into an RBL image.
#   4. Write all artefacts to the git-ignored out/ directory (never commit them).
#
# Safe to run: it only prints the plan and exits non-zero.

set -eu

echo "build.sh: not yet implemented (skeleton only)."
echo "Planned steps:"
echo "  1. verify sdk.lock, SDK checkout and toolchain"
echo "  2. run the external SDK build for target bk7256"
echo "  3. python3 -I tools/pack-rbl.py -> out/"
exit 1
