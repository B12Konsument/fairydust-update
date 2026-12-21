#!/bin/sh
# Run in the m1n1 directory of the mounted Asahi ESP from macOS Recovery.
set -eu
cd "$(dirname "$0")"
diskutil info "$PWD" 2>/dev/null | grep -qi '@ESP_PARTUUID@' || {
    diskutil info "$(df -P . | awk 'END {print $1}')" | grep -qi '@ESP_PARTUUID@' || exit 1
}
digest() {
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{print $1}'
    else
        openssl dgst -sha256 "$1" | awk '{print $NF}'
    fi
}
test "$(digest stock-j293.bin)" = @STOCK_HASH@
test ! -e stock-j293.restore
cp stock-j293.bin stock-j293.restore
cmp stock-j293.bin stock-j293.restore
sync
mv -f stock-j293.restore boot.bin
sync
cmp stock-j293.bin boot.bin
if test -f fairydust.on; then mv -f fairydust.on fairydust.off; fi
sync
echo 'Originales m1n1-Abbild wiederhergestellt. Asahi kann nun gestartet werden.'
