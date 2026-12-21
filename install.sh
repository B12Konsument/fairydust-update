#!/bin/bash
# Install only the updater for an existing, compatible J293 deployment.
set -euo pipefail
export PATH=/usr/bin:/bin
cd "$(dirname "$0")"
dir=/usr/local/lib/fairydust-update
link=/usr/local/bin/fairydust-update
hook=/etc/pacman.d/hooks/99-fairydust-update.hook
if (( EUID != 0 )); then
    (cd app && sha256sum --check ../SHA256SUMS)
    ./app/fairydust-update --check
    echo "Install the local updater and pacman notification hook? [y/N]"
    read -r answer
    [[ $answer == y || $answer == Y ]] || exit 1
    sudo /usr/bin/bash "$PWD/install.sh" --install "$(sha256sum SHA256SUMS | cut -d' ' -f1)"
    exit
fi
[[ ${1:-} == --install && ${2:-} =~ ^[0-9a-f]{64}$ ]] || { echo "Run ./install.sh as your regular user."; exit 1; }
umask 022
for file in "$dir" "$link" "$hook"; do
    if [[ -e "$file" || -L "$file" ]]; then echo "Already exists: $file"; exit 1; fi
done
stage=$(mktemp -d /usr/local/lib/.fairydust-update.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
install -m644 SHA256SUMS "$stage/"
echo "$2  $stage/SHA256SUMS" | sha256sum -c -
install -m644 app/{PKGBUILD.in,RECOVERY.txt,commits.json,fairydust.patch,grub-2s.cfg,restore-macos.sh,99-fairydust-update.hook,fairydust-update.path,fairydust-update.service} "$stage/"
install -m755 app/{fairydust-update,notify} "$stage/"
(cd "$stage" && sha256sum --check SHA256SUMS)
"$stage/fairydust-update" --audit-install
chmod 755 "$stage"
mv -T "$stage" "$dir"
trap - EXIT
ln -s "$dir/fairydust-update" "$link"
install -Dm644 "$dir/99-fairydust-update.hook" "$hook"
cmp "$hook" "$dir/99-fairydust-update.hook"
echo 'Updater installed. See README for the optional KDE notification service.'
