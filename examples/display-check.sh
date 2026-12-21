#!/bin/bash
# Read-only KDE / DRM observation, run from the logged-in user session.
set -u
echo "Time $(date --iso-8601=seconds)"
uname -r
pacman -Q linux-asahi linux-asahi-fairydust m1n1 uboot-asahi mesa
echo "m1n1"
sha256sum /boot/efi/m1n1/boot.bin
echo "Device Tree"
d=/proc/device-tree
if [[ -f $d/aliases/dcpext ]]; then
    node=$d$(tr -d '\0' < "$d/aliases/dcpext")
    for prop in status apple,connector-type; do tr '\0' '\n' < "$node/$prop"; done
    od -An -tx1 "$node/apple,dptx-phy"
fi
for port in /sys/class/typec/port[0-9]; do
    echo "$port"
    tr '\0' '\n' < "$port/device/of_node/connector/label"
    cat "$port"/{data_role,power_role}
done
for status in /sys/class/drm/card*-*/status; do
    p=${status%/status}
    echo "${p##*/} $(cat "$status") $(cat "$p/enabled")"
    if [[ -s $p/modes ]]; then head -12 "$p/modes"; fi
done
kscreen-doctor -o
glxinfo -B | grep -Ei 'direct rendering|accelerated|renderer|device|vendor|version string'
journalctl -k -b --no-pager -g 'apple-drm|apple-dcp|dpxbar|typec|tps659|atcphy|atc-phy|asahi.*gpu|[dD]isplay[pP]ort|drm.*(error|fail)|apple-dart.*fault' -n 100
