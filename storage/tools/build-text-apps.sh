#!/bin/bash
# Builds the files every text-mode app VM starts from:
#   guest-vmlinuz, guest-initramfs   the VM's kernel and starter
#   text-apps.qcow2                  the shared, read-only app disk
set -euo pipefail
. "$(dirname "$0")/../../build/lib.sh"
require_root

root=$WORK/text-apps
starter=$WORK/guest-initramfs
guest=$REPO/guest-tools/linux
mkdir -p "$OUT/images"

say "Installing the text apps"
new_alpine_root "$root" ca-certificates ncurses-terminfo-base nano w3m mc bc nethack
chroot "$root" adduser -D -g "BubblyVM app" app
install -m 755 "$guest/bubbly-guest-init" "$root/sbin/"
install -m 755 "$guest/bubbly-calculator" "$root/usr/bin/"
install -D -m 644 "$guest/start.html" "$root/usr/share/bubbly/start.html"

say "Building the VM starter"
get_kernel "$root" linux-virt
rm -rf "$starter"
mkdir -p "$starter"/{bin,dev,proc,sys,root}
new_alpine_root "$WORK/busybox" busybox-static
cp "$WORK/busybox/bin/busybox.static" "$starter/bin/busybox"
install -m 755 "$guest/initramfs-init" "$starter/init"
"$REPO/build/scripts/copy-modules.py" "$WORK/linux-virt" "$starter" \
    virtio_blk ext4 virtio_net virtio_balloon virtio_rng af_packet
pack_initramfs "$starter" "$OUT/images/guest-initramfs"
install -m 644 "$WORK/linux-virt/boot/vmlinuz-virt" "$OUT/images/guest-vmlinuz"

say "Packing the app disk"
rm -f "$WORK/text-apps.ext4" "$OUT/images/text-apps.qcow2"
mke2fs -q -t ext4 -O ^has_journal -m 0 -L text-apps -d "$root" "$WORK/text-apps.ext4" 512M
qemu-img convert -c -O qcow2 "$WORK/text-apps.ext4" "$OUT/images/text-apps.qcow2"
rm -f "$WORK/text-apps.ext4"
chmod 444 "$OUT/images/text-apps.qcow2"
chmod 644 "$OUT/images/guest-initramfs"
ls -lh "$OUT/images"
