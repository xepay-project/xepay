#!/bin/sh
# Copyright (c) 2026 Aldianokto
# Distributed under the Apache License, see the accompanying
# file LICENSE or https://www.apache.org/licenses/LICENSE-2.0.

# Build a .deb package from a release archive of the project.
#
#   packaging/deb/build-deb.sh <version> <amd64|arm64> <path-to-xepay-linux-*.tar.gz> [output-dir]
#
# Example:
#   packaging/deb/build-deb.sh 0.1.1 amd64 xepay-linux-x64.tar.gz dist/
#
# It only repackages the binaries that the release workflow built; it does not compile anything.
# The package creates a "xepay" system user and a data directory /var/lib/xepay, installs the
# systemd unit but does NOT start or enable it, and never deletes the data directory (it holds
# wallet.dat), not even on purge.
# Written without being run; test it on a throw-away machine first.

set -eu

if [ "$#" -lt 3 ]; then
    echo "usage: $0 <version> <amd64|arm64> <release-archive.tar.gz> [output-dir]" >&2
    exit 2
fi

VERSION="$1"
ARCH="$2"
ARCHIVE="$3"
OUT="${4:-.}"

case "$ARCH" in
    amd64|arm64) ;;
    *) echo "architecture must be amd64 or arm64" >&2; exit 2 ;;
esac

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
PKG="$WORK/xepay_${VERSION}_${ARCH}"

mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/lib/systemd/system" "$PKG/usr/share/doc/xepay"

# Binaries from the release archive.
tar -xzf "$ARCHIVE" -C "$WORK"
for bin in xepay xepayd xepay-miner xepay-genesis; do
    install -m 0755 "$WORK/$bin" "$PKG/usr/bin/$bin"
done

# systemd unit: the packaged binaries live in /usr/bin.
sed 's#/usr/local/bin/#/usr/bin/#' "$ROOT/contrib/systemd/xepayd.service" > "$PKG/lib/systemd/system/xepayd.service"
chmod 0644 "$PKG/lib/systemd/system/xepayd.service"

install -m 0644 "$ROOT/contrib/xepay.conf.example" "$PKG/usr/share/doc/xepay/xepay.conf.example"
install -m 0644 "$ROOT/LICENSE" "$PKG/usr/share/doc/xepay/copyright"

sed -e "s/@VERSION@/$VERSION/" -e "s/@ARCH@/$ARCH/" "$HERE/control.in" > "$PKG/DEBIAN/control"
install -m 0755 "$HERE/postinst" "$PKG/DEBIAN/postinst"
install -m 0755 "$HERE/prerm" "$PKG/DEBIAN/prerm"

mkdir -p "$OUT"
dpkg-deb --root-owner-group --build "$PKG" "$OUT/xepay_${VERSION}_${ARCH}.deb"
echo "built $OUT/xepay_${VERSION}_${ARCH}.deb"
