# Versions used by every build script. Change them here only.
# shellcheck shell=bash disable=SC2034
ALPINE_BRANCH=v3.25
ALPINE_VERSION=3.25.1
ALPINE_SHA256=b1382140c8e6c1b83d2aa7a1e2f1ea96d049110e9e75f79ea64af63ec0fa5a53
ALPINE_MIRROR=${ALPINE_MIRROR:-https://dl-cdn.alpinelinux.org/alpine}

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
WORK=$REPO/build/work
OUT=$REPO/build/out
