# Recovery and rollback

[Start here](../README.md) · [First installation](first-install.md) · [Updates](updates.md)

**Identify your installation phase first.** Both GRUB entries share the device tree in the [m1n1 stage 2 image](https://asahilinux.org/docs/alt/boot-process-guide/). Selecting Arch Linux alone cannot undo a broken image.

## During the first installation

If staging completed and Linux still runs, use the same reviewed checkout and run these commands before any further kernel or firmware updates.

```bash
sudo ./tools/first-install stock
sudo cmp /boot/efi/m1n1/boot.bin /boot/efi/m1n1/stock-j293.bin
test ! -e /boot/efi/m1n1/fairydust.on && echo "Fairydust marker disabled"
```

A successful comparison prints nothing. Verify the marker is disabled, then boot Arch Linux and confirm the stock release with `uname -r`. Both packages stay installed. In the trial phase you can retry `test` from stock while the saved baseline still matches.

If `stage` stopped partway through, do not rerun it blindly or delete the state directory. A cancelled pacman transaction can leave backups, a preset and the recovery files behind. Check the transaction log and compare the current files with the pre-installation backup if it exists.

```bash
pacman -Q linux-asahi linux-asahi-fairydust
sudo cat /var/lib/asahi-fairydust/first-install/manifest.json
sudo cmp /var/lib/asahi-fairydust/first-install/boot.bin /boot/efi/m1n1/boot.bin
sudo grub-script-check /boot/grub/grub.cfg
```

A missing Fairydust package is expected if installation was cancelled. A failed comparison means the boot image has changed. Check the saved stock file hashes and GRUB selection before rebooting. The archive at `/var/lib/asahi-fairydust/first-install/boot.tar` includes the old boot files and configuration. Inspect it with `sudo tar -tf` followed by its path. Never extract the entire archive onto a live system. If checks fail, keep the working session open and get help with the differing files.

## After installing the updater

If Linux still boots, run `fairydust-update --stock` and review the result. It restores the stock device tree and removes the selection marker. A subsequent `--check` can report that Fairydust needs reactivation. This is expected in stock mode.

## If neither kernel boots

Disconnect the display, shut down and hold the power button for startup options. Enter macOS Recovery and open Terminal. Identify the Asahi ESP with `diskutil list` and `diskutil info`. Match its partition UUID against your saved record before mounting it. Follow the **generated** `m1n1/RECOVERY.txt` on that ESP. The matching generated script checks the partition and the hash of `stock-j293.bin` before restoring `boot.bin` and disabling the marker. Never use raw repository templates or a stale boot image. If the partition or hash differs, stop.

## Backups

The updater stores timestamped boot archives under `/var/lib/asahi-fairydust/updates/`. Keep a separate offline copy of the current verified recovery files. An archive of `/boot` may already contain the experimental image.

## Retire the updater

To retire the updater, first switch to stock and verify a successful stock boot. Disable the optional path unit with `systemctl --user disable --now fairydust-update.path`, remove only the user unit links created during [KDE setup](updates.md#optional-kde-notifications) and run `systemctl --user daemon-reload`. Remove the hook, symlink and app directory listed under [installation](updates.md#install-the-updater-once). This leaves both kernel packages and recovery files intact.
