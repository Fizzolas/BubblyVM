#!/bin/bash
# Builds everything, in order. The result is build/out/bubblyvm.iso
set -euo pipefail
. "$(dirname "$0")/lib.sh"
require_root
for tool in curl cpio depmod grub-mkrescue mke2fs mksquashfs mformat python3 qemu-img xorriso; do
    command -v "$tool" > /dev/null || die "'$tool' is missing. See docs/BUILD_SETUP.md, step 1."
done
"$REPO/storage/tools/build-text-apps.sh"
"$REPO/host/build-image.sh"
say "Done. Try it with: build/scripts/run-image.sh"
