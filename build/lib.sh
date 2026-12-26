# Helpers shared by the build scripts.
# shellcheck shell=bash
. "$(dirname "${BASH_SOURCE[0]}")/config.sh"

say() { printf '\n==> %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

require_root() {
    [ "$(id -u)" = 0 ] || die "Run this with sudo. It needs to set file owners inside the image."
}

# new_alpine_root DIR PACKAGE...
# Makes a fresh Alpine Linux folder tree with the given packages in it.
# apk checks the signature of every package it installs.
new_alpine_root() {
    local root=$1 archive=$WORK/alpine-$ALPINE_VERSION.tar.gz
    shift
    mkdir -p "$WORK"
    if ! echo "$ALPINE_SHA256  $archive" | sha256sum --check --status 2>/dev/null; then
        curl -fsSL --retry 3 -o "$archive" \
            "$ALPINE_MIRROR/$ALPINE_BRANCH/releases/x86_64/alpine-minirootfs-$ALPINE_VERSION-x86_64.tar.gz"
        echo "$ALPINE_SHA256  $archive" | sha256sum --check --quiet \
            || die "The Alpine download does not match its expected checksum."
    fi
    rm -rf "$root"
    mkdir -p "$root"
    tar -xzf "$archive" -C "$root"
    printf '%s\n' "$ALPINE_MIRROR/$ALPINE_BRANCH/main" \
        "$ALPINE_MIRROR/$ALPINE_BRANCH/community" > "$root/etc/apk/repositories"
    alpine_apk "$root" add --quiet --no-cache --no-progress "$@"
}

# alpine_apk ROOT ARGUMENT...
# Runs Alpine's own package tool on ROOT. It works from any Linux system.
alpine_apk() {
    local root=$1
    shift
    "$root/lib/ld-musl-x86_64.so.1" --library-path "$root/lib:$root/usr/lib" \
        "$root/sbin/apk" --root "$root" "$@"
}

# get_kernel ROOT NAME
# Downloads and unpacks kernel package NAME into $WORK/NAME.
get_kernel() {
    local root=$1 name=$2 package
    rm -rf "${WORK:?}/$name" "$WORK/$name-package"
    mkdir -p "$WORK/$name" "$WORK/$name-package"
    alpine_apk "$root" fetch --quiet --no-cache --output "$WORK/$name-package" "$name"
    package=$(ls "$WORK/$name-package/$name"-[0-9]*.apk)
    alpine_apk "$root" verify --quiet "$package"
    tar -xzf "$package" -C "$WORK/$name" 2>/dev/null
    # Ubuntu's depmod cannot read gzipped modules, so unpack them.
    find "$WORK/$name/lib/modules" -name '*.ko.gz' -print0 | xargs -0 -P "$(nproc)" -n 200 gunzip
    rm -f "$WORK/$name"/lib/modules/*/vmlinuz
}

# pack_initramfs DIR FILE
pack_initramfs() {
    (cd "$1" && find . -print0 | cpio --null --create --format=newc --owner=0:0 --quiet) \
        | gzip -1 > "$2"
}
