# Build and install Fairydust on a stock J293

[Start here](../README.md) · [Recovery](recovery.md) · [Updates](updates.md) · [Technical reference](reference.md)

This guide starts with a working Arch Linux ARM installation on a 2020 13-inch M1 MacBook Pro. You will build a separate pacman package, keep the stock kernel, select Fairydust manually for a test and decide whether to make it the default.

> [!WARNING]
> The original Mac booted using machine-specific scripts. This guide adapts those steps into a new [first-install helper](../tools/first-install). Its write operations have been tested with simulated files and package transactions. A complete fresh installation with this helper on physical hardware is still unverified.
>
> [m1n1 loads the device tree before GRUB](https://asahilinux.org/docs/alt/boot-process-guide/). A bad image can disable both kernels. Read [Recovery](recovery.md) now. Confirm that you can enter macOS Recovery and open Terminal, and back up your data before proceeding.

Use Bash. Run one step at a time and **stop at the first error**. Keep the charger connected. Do not start a parallel system update. If you only want the package, stop after step 3.

## 1. Update stock Asahi and install build tools

Check the hardware, boot layout and available space first.

```bash
tr '\0' '\n' </proc/device-tree/compatible
uname -m
getconf PAGESIZE
cat /proc/cmdline
lsblk -o NAME,TYPE,FSTYPE,MOUNTPOINTS
findmnt -no TARGET,FSTYPE,FSROOT --target /boot
findmnt -no TARGET,FSTYPE,PARTUUID --mountpoint /boot/efi
df -h "$HOME" /boot /boot/efi /var
pacman -Q linux-asahi m1n1 uboot-asahi asahi-scripts grub mkinitcpio
```

Continue only if all of these apply.

- The device lists `apple,j293`, architecture `aarch64` and page size `16384`. Try your stock kernel with a known-good USB-C DisplayPort cable first. If native video already works, you can stop here.
- The root filesystem is unencrypted Btrfs, subvolume `@`. The first findmnt command reports `/ btrfs /@`. The kernel uses `root=UUID=…` and `rootflags=subvol=@`. The FAT EFI system partition (ESP) is mounted at `/boot/efi`.
- You use the stock m1n1, U-Boot, mkinitcpio and GRUB configuration. Arch Linux is entry 0. No existing `/boot/grub/custom.cfg`, separate `/boot`, custom kernel arguments, or older Fairydust setup. The helper does not migrate other layouts.
- You have over **20 GiB** for the build in your home directory, over **3 GiB** for staging on the boot and state filesystems and over **100 MiB** free on the ESP. Leave extra space when these share a partition.
- You do not need third-party DKMS modules for boot. This build provides no Fairydust headers for DKMS.

Use a full system update to get the newest stock kernel and matching headers available to your configured repositories. Review the transaction before accepting it.

```bash
sudo pacman -Syu --needed linux-asahi linux-asahi-headers base-devel git python \
  rust clang libelf pahole cpio perl curl gnupg libarchive tar xz
```

Use the distribution Rust package. If pacman proposes removing your existing toolchain or replacing unrelated packages, stop and resolve the conflict first. The builder verifies and extracts `rust-src`, `rust-bindgen`, `bc` and `dtc` into a temporary build directory. It checks that Rust and rust-src match and runs the kernel's Rust availability check.

**Boot the updated stock system first** if a kernel or boot component changed. Verify that it works before continuing.

```bash
uname -r
pacman -Q linux-asahi linux-asahi-headers rust
pacman -Qql linux-asahi | grep '/vmlinuz$'
```

Both Asahi package versions must match. The directory immediately above `vmlinuz` must match `uname -r`. Do not downgrade to the [example version](reference.md#hardware-observations-and-limits).

## 2. Get the code and check compatibility

```bash
git clone https://github.com/B12Konsument/fairydust-update.git
cd fairydust-update
git rev-parse HEAD
(cd app && sha256sum -c ../SHA256SUMS)
```

Keep this checkout unchanged until the first boot is complete. Review the [updater](../app/fairydust-update), [package recipe](../app/PKGBUILD.in), [patch](../app/fairydust.patch), [first-install helper](../tools/first-install) and [boot templates](../app). The checksums cover the app files and detect accidental changes. They cannot establish trust in a checkout.

```bash
python3 -B -m unittest discover -s tests -v
./app/fairydust-update --upstream
```

The upstream check compares the Fairydust history and patch with the local recipe and checks the stock headers against the Arch Linux ARM config. If the branch or package format has changed, **stop**. A new upstream release may need a port. Never fix a mismatch by replacing a checksum or skipping the guard.

For a first installation, also run this read-only check. It needs root access to inspect protected GRUB files. Builders who only want a package can skip it.

```bash
sudo ./tools/first-install check
```

Expect `Stock layout verified`. Save the reported release. The updater's `--check` option and `./install.sh` require both kernels and come later.

## 3. Build the package

Run as your regular user **without sudo** from the repository directory.

```bash
./app/fairydust-update --build-only
```

The builder downloads the matching Asahi sources, applies the reviewed patch to three files, checks the toolchain and compiles with six jobs. It validates the kernel, module list and J293 device tree. For a preparation run before compiling, run `./app/fairydust-update --prepare`. The full build repeats preparation.

The final output includes `Package:` and `SHA-256:`. Copy the absolute package path and the 64-character digest from **this build** into the prompts below, without the labels or quotes. Keep this shell open for step 4.

```bash
read -r -p 'Package path: ' pkg
read -r -p 'SHA-256: ' digest
pacman -Qip "$pkg"
sha256sum -- "$pkg"
```

Check for `linux-asahi-fairydust`, `aarch64`, the expected base version and the same digest. The file stays in a build directory under `~/.cache/fairydust-update/`. Inspect that directory's `build.log` if compilation fails. This recipe expects the standard ALARM `.pkg.tar.xz` format.

**Build-only users can stop here.** No package has been installed. For a first boot, continue below. Running `pacman -U` alone skips the preset, boot checks and recovery setup.

## 4. Install alongside stock and save the recovery kit

Use only the package you just built from trusted sources. The following command writes system files. Confirm the stage prompt and review pacman's transaction. The only new kernel package should be `linux-asahi-fairydust`. Decline replacements or removals of stock packages.

```bash
sudo ./tools/first-install stage "$pkg" "$digest"
```

This saves the original boot files under `/var/lib/asahi-fairydust/first-install/` and keeps the local package under `/var/lib/asahi-fairydust/packages/`. It installs the dedicated mkinitcpio preset before pacman runs, verifies the modules and initramfs, and writes a GRUB test menu gated by an EFI marker. It leaves `boot.bin` unchanged. The test entry is still hidden.

Wait for `Staged. Stock boot is unchanged.` If staging fails, follow [partial installation recovery](recovery.md#during-the-first-installation) before rebooting.

```bash
pacman -Q linux-asahi linux-asahi-fairydust
sudo grub-script-check /boot/grub/custom.cfg
sudo cmp /boot/efi/m1n1/boot.bin /boot/efi/m1n1/stock-j293.bin
findmnt -no PARTUUID --mountpoint /boot/efi
cat /boot/efi/m1n1/RECOVERY.txt
```

Both packages must be listed. The syntax check and comparison should succeed silently. Match the partition UUID with the generated recovery instructions. Copy the following files to a **separate mounted drive** readable from macOS Recovery. Use its actual mount point at the prompt.

```bash
read -r -p 'External drive mount point: ' drive
save_recovery_kit() (
  set -eu
  mountpoint -q -- "$drive"
  test "$(findmnt -no MAJ:MIN --mountpoint "$drive")" != "$(findmnt -no MAJ:MIN --mountpoint /)"
  test "$(findmnt -no MAJ:MIN --mountpoint "$drive")" != "$(findmnt -no MAJ:MIN --mountpoint /boot/efi)"
  dest="$drive/fairydust-j293-recovery"
  mkdir -- "$dest"
  for file in stock-j293.bin restore-macos.sh RECOVERY.txt; do
    cp -- "/boot/efi/m1n1/$file" "$dest/"
    cmp -- "/boot/efi/m1n1/$file" "$dest/$file"
  done
  sync
  sha256sum "$dest/stock-j293.bin"
)
save_recovery_kit
```

Check the printed hash against `RECOVERY.txt`. Verify that you can open the instructions independently of Linux. Safely eject the drive. The repository templates contain placeholders and cannot replace these generated files.

## 5. Test the first boot

**This is the step that changes the shared device tree.** Keep the lid open, connect power to the rear port and connect a DisplayPort-capable monitor to the **front left USB-C port**. Save your work.

```bash
sudo ./tools/first-install test
```

Type `TEST` only when recovery is ready. The helper verifies the stock backup, package and boot files, replaces the J293 tree in the existing m1n1 image and sets the marker. It leaves the stock kernel as GRUB's default. No automatic reboot occurs.

After `Test ready`, check the image against the marker. The following command must print `boot.bin: OK`.

```bash
(cd /boot/efi/m1n1 && printf '%s  boot.bin\n' "$(cat fairydust.on)" | sha256sum -c -)
```

Restart manually. Within **12 seconds** select **Arch Linux - Fairydust … (USB-C)** in GRUB. If you miss it, the stock kernel boots with the shared test tree. Restart and select the test entry. If neither kernel starts, use the [Recovery instructions](recovery.md#if-neither-kernel-boots).

After login, return to the same checkout. Check the kernel, the external monitor and hardware rendering.

```bash
uname -r
pacman -Q linux-asahi linux-asahi-fairydust
grep -H . /sys/class/drm/card*-*/status
./examples/display-check.sh
```

The running release must end in `-ARCH-fairydust`. In KDE, open **System Settings → Display & Monitor**, enable the external display and select a mode the monitor advertises. The diagnostic script uses `kscreen-doctor` from `libkscreen` and `glxinfo` from `mesa-utils` for the KDE and renderer checks. Look for an external connector marked `connected`, a visible image and an Apple GPU renderer instead of `llvmpipe`. Inspect the kernel messages for persistent display or PHY errors. Redact logs before sharing them.

Try unplugging and reconnecting the monitor. Test sleep and wake only after saving your work. If the display fails, use `sudo ./tools/first-install stock` from the same checkout to restore the stock image and disable the marker. Verify the [rollback](recovery.md#during-the-first-installation) before restarting.

## 6. Make Fairydust the default

Only do this after a successful test while running the new kernel. The helper checks the running release and the staged image again.

```bash
sudo ./tools/first-install promote
./app/fairydust-update --check
```

Expect `Fairydust · 2 seconds` and `No action needed`. The regular Arch Linux entry remains available. The shared device tree still applies to both entries.

Finish with **[Install the updater once](updates.md#install-the-updater-once)** before the next system update. After that, use [routine updates](updates.md#routine-updates). The first-install helper is tied to the original backup and should not be used after further system changes.
