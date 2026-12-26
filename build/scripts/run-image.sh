#!/bin/sh
# Opens the finished BubblyVM image in a window. Your own disks are not used.
# usage: run-image.sh [path to the .iso file]
iso=${1:-$(dirname "$0")/../out/bubblyvm.iso}
if [ ! -f "$iso" ]; then
    echo "No image at $iso. Build it first: sudo build/build-all.sh" >&2
    exit 1
fi
if [ -w /dev/kvm ]; then
    speed="-accel kvm -cpu host"
else
    echo "KVM is not available, so BubblyVM will run slowly."
    speed="-accel tcg -cpu max"
fi
# shellcheck disable=SC2086 # $speed is several options on purpose.
exec qemu-system-x86_64 -machine q35 $speed -m 2048 -smp 2 \
    -cdrom "$iso" -nic user,model=e1000e -no-reboot
