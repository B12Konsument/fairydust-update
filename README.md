# fairydust-update

Experimental updater for **native USB-C DisplayPort Alt Mode** on the 13-inch M1 MacBook Pro (2020, A2338, **J293**) running Arch Linux ARM with Asahi Linux. This project maintains an **existing dual-kernel installation**. It does not set up a first Fairydust boot.

> [!WARNING]
> m1n1 supplies the device tree **before GRUB**. Both kernels can fail to boot if that shared image is broken. Verify access to macOS or Recovery and keep an independent backup of the current stock image and recovery instructions before changing boot files.

[Quick start](#quick-start) · [Compatibility](#compatibility) · [Recovery](#recovery) · [Sources](#sources-and-licenses)

## Quick start

If the updater is already installed, run this command **after all Arch updates finish and before rebooting**.

```bash
fairydust-update --check
```

| Exit code | Next step |
| --- | --- |
| 0 | The installed kernels and boot files match. The running kernel may still be older. |
| 2 | To activate or update Fairydust, run `fairydust-update` as your regular user. Review the proposed changes before typing `y` or `yes`. Press Enter to cancel. |
| 1 | A check failed. Resolve the cause before rebooting. Keep all safety checks enabled. |

To use the stock Asahi device tree and GRUB selection, run `fairydust-update --stock`. This keeps the Fairydust package installed. Running the updater again without options can reactivate Fairydust.

The installer requires both kernels. The templates contain placeholders. Never copy them directly to the EFI partition. If boot fails, follow the instructions in the device-specific `m1n1/RECOVERY.txt` on your Asahi EFI partition.

## What it does

The updater targets the installed `linux-asahi` version. It checks the corresponding Arch Linux ARM recipe and config, then applies upstream changes to three files from [fairydust.patch](app/fairydust.patch) using a [local package template](app/PKGBUILD.in). The downloaded PKGBUILD is parsed as text. The tool checks the patch, upstream history and resulting source files. A changed upstream branch, config or recipe can block an update and require review.

The build runs as your normal user. The installed command asks for confirmation before using sudo to back up boot files, install a separate `linux-asahi-fairydust` package if needed and update the shared boot image. It preserves `linux-asahi`. If only the boot image or marker needs attention, it can skip the build. With the marker present, GRUB shows the menu for two seconds and selects Fairydust by default. There is no automatic reboot.

## Compatibility

This is a narrow reference implementation. A different boot layout, kernel package or custom configuration requires porting and review.

| Area | Expected setup |
| --- | --- |
| Hardware | Apple J293, ARM64. Use the **front left USB-C port**, farthest from the hinge. |
| Filesystems | Btrfs root subvolume `@` including `/boot`, kernel arguments `root=UUID=… rootflags=subvol=@`, FAT ESP at `/boot/efi` matching the partition reported by m1n1. |
| Boot chain | Standard Asahi m1n1 and U-Boot, GRUB with stock entry 0 and `custom.cfg` included. The installed custom menu must match the [rendered template](app/grub-2s.cfg). |
| Kernel layout | Both packages installed, Fairydust kernel and initramfs in `/boot/fairydust/`, J293 DTB under `/usr/share/linux-asahi-fairydust/`. The [preset](examples/linux-asahi-fairydust.preset) in `/etc/mkinitcpio.d/` and [config](examples/mkinitcpio.conf) in `/boot/fairydust/` must match exactly. |
| Rollback | Keep the exact installed Fairydust package as a `.pkg.tar.xz` under `/var/lib/asahi-fairydust/packages/` or the original `stage-7.3.9-j293/` directory there. |
| Tools | Python 3.11+, bash, pacman, sudo, util-linux, GNU coreutils, tar, mkinitcpio, kmod and GRUB utilities. For builds use matching `linux-asahi-headers`, Arch Rust, base-devel, clang, libelf, pahole, cpio, perl, curl, bsdtar, gpgv and xz. See the [recipe](app/PKGBUILD.in). |

For builds, allow over 20 GiB free under `~/.cache/fairydust-update/`. The tool uses six jobs and stages signed packages for bc, dtc, rust-bindgen and matching rust-src locally. It expects makepkg to produce `.pkg.tar.xz`. Boot changes require over 70 MiB free on the ESP and over 2 GiB in the backup location. Leave additional space for accumulated backups.

## Check the sources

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

The last three modes can run without an installed Fairydust package. Preparing and building execute source code locally. Review the sources and use a trusted checkout.

## Install the updater on a matching deployment

Start from a healthy dual-kernel setup where `./app/fairydust-update --check` returns 0. Run `./install.sh` as your regular user. It asks for confirmation, checks the rollback package and boot layout with sudo, and refuses to overwrite an existing installation. It installs the app under `/usr/local/lib/fairydust-update/`, a symlink in `/usr/local/bin/` and a hook at `/etc/pacman.d/hooks/99-fairydust-update.hook`. It does not install a kernel.

### Optional KDE notifications

With systemd user services, libnotify and Konsole, run these commands as the desktop user.

```bash
systemctl --user link /usr/local/lib/fairydust-update/fairydust-update.{service,path}
systemctl --user daemon-reload
systemctl --user enable --now fairydust-update.path
```

The pacman hook touches `/run/fairydust-update.pending` after transactions affecting kernel device trees or Asahi boot files. A user service waits for the pacman lock to clear and checks whether to offer a terminal. Arch-Update itself stays unchanged. Notifications can be missed, especially outside a desktop session. Finish **all** update transactions and defer any reboot prompt before running the updater.

## Recovery

- **Linux still boots** — run `fairydust-update --stock` and review the result. It restores the stock device tree and removes the selection marker. A subsequent `--check` can report that Fairydust needs reactivation. This is expected in stock mode.
- **Neither kernel boots** — disconnect the display, shut down and hold the power button for startup options. Enter macOS Recovery and open Terminal. Identify the Asahi ESP with `diskutil list` and `diskutil info`. Match its partition UUID against your saved record before mounting it. Follow the **generated** `m1n1/RECOVERY.txt` on that ESP. The matching generated script checks the partition and the hash of `stock-j293.bin` before restoring `boot.bin` and disabling the marker. Never use raw repository templates or a stale boot image. If the partition or hash differs, stop.
- **Backups** — the updater stores timestamped boot archives under `/var/lib/asahi-fairydust/updates/`. Keep a separate offline copy of the current verified recovery files. An archive of `/boot` may already contain the experimental image.

To retire the updater, first switch to stock and verify a successful stock boot. Disable the optional path unit with `systemctl --user disable --now fairydust-update.path`, remove only the user unit links created above and run `systemctl --user daemon-reload`. Remove the hook, symlink and app directory listed under installation. This leaves both kernel packages and recovery files intact.

## Hardware observations and limits

The original J293 deployment used `7.3.9-1-1-ARCH-fairydust` with a 3840 × 1600 external display at 75 Hz and Apple GPU acceleration. Initial DPAVSERV timeout and ATC PHY retry messages were observed. One successful setup cannot establish reliability across docks, sleep, hotplug, future kernels or other models. The public version discovers local IDs at runtime. A fresh privileged install and a full kernel upgrade with this generalized version remain untested.

After reboot, use `uname -r` and [examples/display-check.sh](examples/display-check.sh) in KDE to inspect DRM connectors, modes, rendering and logs. The script uses kscreen-doctor and glxinfo. Redact device identifiers and logs before sharing output.

## Sources and licenses

- [AsahiLinux/linux Fairydust changes](https://github.com/AsahiLinux/linux/compare/bd1986180244329d2041ba4b4c46e7bed4fe2c06...31f16a7e405993631cefda7a90e7c902f105b5f5) supply the kernel work. This project uses the J293-relevant changes in `t8103-jxxx.dtsi`, `tipd/core.c` and `tipd/tps6598x.h`. See [commit subjects](app/commits.json), [GPL v2](LICENSES/GPL-2.0.txt) and upstream SPDX notices. The tested [Asahi kernel base](https://github.com/AsahiLinux/linux/tree/8488d50bbc52ada419f972adb8625a20d0d096a5) was `asahi-7.3.9-1`.
- Packaging and recovery work builds on [Connor Beleznay's linux-asahi-fairydust](https://github.com/Connorbelez/linux-asahi-fairydust/tree/c4a6c2de7f29fde58f03fbeebfb3a8961a1497b6). See the [upstream MIT notice](LICENSES/Connorbelez-MIT.txt).
- The stock recipe and config come from [asahi-alarm/PKGBUILDs](https://github.com/asahi-alarm/PKGBUILDs/tree/main/linux-asahi) under their upstream terms.

This unofficial community project was developed with AI assistance. It is independent of the upstream projects. The included license texts apply to their respective upstream material. No separate license has been assigned to original additions.

## Contributors

- [@B12Konsument](https://github.com/B12Konsument) — Project owner, hardware testing and validation
- [@codex](https://github.com/codex) — AI-assisted development, kernel integration, automation and documentation
