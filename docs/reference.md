# Technical reference

[Start here](../README.md) · [First installation](first-install.md) · [Updates](updates.md) · [Recovery](recovery.md)

## What it does

The updater targets the installed `linux-asahi` version. It checks the corresponding Arch Linux ARM recipe and config, then applies upstream changes to three files from [fairydust.patch](../app/fairydust.patch) using a [local package template](../app/PKGBUILD.in). The downloaded PKGBUILD is parsed as text. The tool checks the patch, upstream history and resulting source files. A changed upstream branch, config or recipe can block an update and require review.

The build runs as your normal user. The installed command asks for confirmation before using sudo to back up boot files, install a separate `linux-asahi-fairydust` package if needed and update the shared boot image. It preserves `linux-asahi`. If only the boot image or marker needs attention, it can skip the build. After promotion, with the marker present, GRUB shows the menu for two seconds and selects Fairydust by default. There is no automatic reboot.

## Layout after installation

This is a narrow reference implementation. A different boot layout, kernel package or custom configuration requires porting and review.

| Area | Expected setup |
| --- | --- |
| Hardware | Apple J293, ARM64. Use the **front left USB-C port**, farthest from the hinge. |
| Filesystems | Btrfs root subvolume `@` including `/boot`, kernel arguments `root=UUID=… rootflags=subvol=@`, FAT ESP at `/boot/efi` matching the partition reported by m1n1. |
| Boot chain | Standard Asahi m1n1 and U-Boot, GRUB with stock entry 0 and `custom.cfg` included. The installed custom menu must match the [rendered template](../app/grub-2s.cfg). |
| Kernel layout | Both packages installed, Fairydust kernel and initramfs in `/boot/fairydust/`, J293 DTB under `/usr/share/linux-asahi-fairydust/`. The [preset](../examples/linux-asahi-fairydust.preset) in `/etc/mkinitcpio.d/` and [config](../examples/mkinitcpio.conf) in `/boot/fairydust/` must match exactly. |
| Rollback | Keep the exact installed Fairydust package as a `.pkg.tar.xz` under `/var/lib/asahi-fairydust/packages/` or the original `stage-7.3.9-j293/` directory there. |
| Tools | Python 3.11+, bash, pacman, sudo, util-linux, GNU coreutils, tar, mkinitcpio, kmod and GRUB utilities. For builds use git and matching `linux-asahi-headers`, Arch Rust, base-devel, clang, libelf, pahole, cpio, perl, curl, bsdtar, gpgv and xz. See the [recipe](../app/PKGBUILD.in). |

For builds, allow over 20 GiB free under `~/.cache/fairydust-update/`. The tool uses six jobs and stages signed packages for bc, dtc, rust-bindgen and matching rust-src locally. It expects makepkg to produce `.pkg.tar.xz`. Updates require over 70 MiB free on the ESP and over 2 GiB in the backup location. The [first installation](first-install.md) uses higher thresholds. Leave additional space for accumulated backups.

## Commands from a checkout

Review the code before running it. The checksum list detects accidental changes within a checkout. It is not a signature. Offline tests use synthetic device trees and temporary files.

```bash
git clone https://github.com/B12Konsument/fairydust-update.git
cd fairydust-update
(cd app && sha256sum -c ../SHA256SUMS)
python3 -B -m unittest discover -s tests -v
./app/fairydust-update --help
```

On a matching J293, the following commands can run from a checkout without installing the updater.

| Option | Scope |
| --- | --- |
| `--check` | Read the local dual-kernel state. Exit 0 for current, 2 for action needed, 1 for a failed check. |
| `--upstream` | Check GitHub history, patch edits and the ALARM recipe against the installed stock kernel and headers. |
| `--prepare` | Download and validate sources and build tools, then run kernel preparation. |
| `--build-only` | Compile and validate a local package. Leave boot files and installed packages unchanged. |

The last three modes work on a compatible stock system before the first installation. Preparing and building execute source code locally. Review the sources and use a trusted checkout.

## Hardware observations and limits

The original J293 deployment used `7.3.9-1-1-ARCH-fairydust` with a 3840 × 1600 external display at 75 Hz and Apple GPU acceleration. Initial DPAVSERV timeout and ATC PHY retry messages were observed. One successful setup cannot establish reliability across docks, sleep, hotplug, future kernels or other models. The public version discovers local IDs at runtime. A fresh privileged install and a full kernel upgrade with this generalized version remain untested.

After reboot, use `uname -r` and [examples/display-check.sh](../examples/display-check.sh) in KDE to inspect DRM connectors, modes, rendering and logs. The script uses kscreen-doctor and glxinfo. Redact device identifiers and logs before sharing output.

## Sources and licenses

- [AsahiLinux/linux Fairydust changes](https://github.com/AsahiLinux/linux/compare/bd1986180244329d2041ba4b4c46e7bed4fe2c06...31f16a7e405993631cefda7a90e7c902f105b5f5) supply the kernel work. This project uses the J293-relevant changes in `t8103-jxxx.dtsi`, `tipd/core.c` and `tipd/tps6598x.h`. See [commit subjects](../app/commits.json), [GPL v2](../LICENSES/GPL-2.0.txt) and upstream SPDX notices. The tested [Asahi kernel base](https://github.com/AsahiLinux/linux/tree/8488d50bbc52ada419f972adb8625a20d0d096a5) was `asahi-7.3.9-1`.
- Packaging and recovery work builds on [Connor Beleznay's linux-asahi-fairydust](https://github.com/Connorbelez/linux-asahi-fairydust/tree/c4a6c2de7f29fde58f03fbeebfb3a8961a1497b6). See the [upstream MIT notice](../LICENSES/Connorbelez-MIT.txt).
- The stock recipe and config come from [asahi-alarm/PKGBUILDs](https://github.com/asahi-alarm/PKGBUILDs/tree/main/linux-asahi) under their upstream terms.

This unofficial community project was developed with AI assistance. It is independent of the upstream projects. The included license texts apply to their respective upstream material. No separate license has been assigned to original additions.
