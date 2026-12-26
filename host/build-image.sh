#!/bin/bash
# Builds the bootable BubblyVM image: build/out/bubblyvm.iso
set -euo pipefail
. "$(dirname "$0")/../build/lib.sh"
require_root
[ -f "$OUT/images/text-apps.qcow2" ] || die "Run storage/tools/build-text-apps.sh first."

root=$WORK/host
starter=$WORK/host-initramfs
iso=$WORK/iso

say "Installing the host system"
new_alpine_root "$root" busybox-static kmod ncurses-terminfo-base python3 \
    qemu-img qemu-system-x86_64
grep -q '^kvm:' "$root/etc/group" || chroot "$root" addgroup -S kvm
# Log in is not needed: the tile screen is the only thing on the main display.
cp -a "$REPO/host/rootfs/overlay/." "$root/"
chmod 755 "$root"/usr/lib/bubbly/* "$root/usr/bin/bubbly"
install -d "$root/etc/bubbly/tiles" "$root/usr/share/bubbly/images"
install -m 644 "$REPO"/tile-launcher/tiles/*.json "$root/etc/bubbly/tiles/"
install -m 444 "$OUT"/images/* "$root/usr/share/bubbly/images/"
install -D -m 644 -t "$root/usr/lib/bubbly/bubbly" "$REPO"/app-vm-manager/bubbly/*.py
git -c safe.directory="$REPO" -C "$REPO" describe --always --dirty \
    > "$root/etc/bubbly/version" 2>/dev/null || echo development > "$root/etc/bubbly/version"
chroot "$root" python3 -m compileall -q /usr/lib/bubbly/bubbly
chown -R 0:0 "$root/etc/bubbly" "$root/usr/lib/bubbly" "$root/usr/bin/bubbly" "$root/etc/inittab"

say "Adding the kernel and drivers"
get_kernel "$root" linux-lts
"$REPO/build/scripts/copy-modules.py" "$WORK/linux-lts" "$root" \
    arch/x86/kvm drivers/virtio drivers/usb/host drivers/usb/storage drivers/hid \
    drivers/net/ethernet/intel drivers/net/ethernet/realtek drivers/net/ethernet/amd \
    tg3 r8152 cdc_ether vmxnet3 virtio_net virtio_rng af_packet loop overlay squashfs

say "Shrinking the host system"
rm -rf "$root"/usr/share/{man,doc} "$root"/usr/lib/python3*/{test,idlelib,ensurepip,turtledemo,tkinter} \
    "$root"/var/cache/apk/*
rm -f "$WORK/bubblyvm.squashfs"
mksquashfs "$root" "$WORK/bubblyvm.squashfs" -comp zstd -Xcompression-level 19 -quiet -no-progress
rm -rf "$starter"
mkdir -p "$starter"/{bin,dev,proc,sys}
cp "$root/bin/busybox.static" "$starter/bin/busybox"
install -m 755 "$REPO/host/init/initramfs-init" "$starter/init"
"$REPO/build/scripts/copy-modules.py" "$WORK/linux-lts" "$starter" loop squashfs overlay
mv "$WORK/bubblyvm.squashfs" "$starter/bubblyvm.squashfs"

say "Making the bootable image"
rm -rf "$iso"
mkdir -p "$iso/boot/grub"
pack_initramfs "$starter" "$iso/boot/bubblyvm.img"
cp "$WORK/linux-lts/boot/vmlinuz-lts" "$iso/boot/vmlinuz"
cp "$REPO/build/grub/bubblyvm.cfg" "$iso/boot/grub/grub.cfg"
grub-mkrescue -o "$OUT/bubblyvm.iso" "$iso" -- -volid BUBBLYVM > "$WORK/grub.log" 2>&1 \
    || { cat "$WORK/grub.log"; die "The image could not be made."; }
if [ -n "${SUDO_UID:-}" ]; then
    chown -R "$SUDO_UID:$SUDO_GID" "$OUT"
fi
ls -lh "$OUT/bubblyvm.iso"
