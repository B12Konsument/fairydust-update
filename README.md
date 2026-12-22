# fairydust-update

Build, test and update an experimental Asahi Linux kernel for **native USB-C DisplayPort** on the **13-inch MacBook Pro M1 (2020, A2338, J293)** running Arch Linux ARM.

Use the **front left USB-C port**, farthest from the display hinge. The original J293 setup drove an external display at **3840 × 1600 at 75 Hz** with Apple GPU acceleration.

## Start here

| Your setup | What to do |
| --- | --- |
| I have stock Asahi Linux and want my first external display | **[Build and install Fairydust step by step](docs/first-install.md)** |
| I only want to compile the kernel package | [Prepare the system](docs/first-install.md#1-update-stock-asahi-and-install-build-tools), then [build without installing](docs/first-install.md#3-build-the-package) |
| Both kernels work and I want update notifications | [Install the updater and optional KDE integration](docs/updates.md#install-the-updater-once) |
| I already use the updater | [After Arch-Update, before rebooting](docs/updates.md#routine-updates) |
| A test failed or my Mac will not boot | **[Restore stock boot](docs/recovery.md)** |

> [!WARNING]
> The first-install helper targets one specific J293 boot layout. Both kernels share the m1n1 device tree before GRUB starts. A bad image can prevent **both** from booting. Verify macOS Recovery access and make an independent backup before testing.

## Which kernel will I get?

The build follows the version of `linux-asahi` installed from your configured Arch Linux ARM repositories. It checks the matching headers and applies the reviewed Fairydust changes for J293. A newer Asahi release or upstream patch can require a new port. The tool stops when those checks fail.

For example, the original installation used `7.3.9.asahi1-1` and produced `7.3.9-1-1-ARCH-fairydust`. You do not need to pin that version. This repository distributes source and build tools. You compile the package on your Mac.

**First installation** uses `tools/first-install` to stage a second kernel and test it with stock still selected by default. **Later updates** use `fairydust-update`. The top-level `install.sh` installs only the updater.

[Technical reference](docs/reference.md) · [Tested hardware and limitations](docs/reference.md#hardware-observations-and-limits) · [Upstream sources and licenses](docs/reference.md#sources-and-licenses)

## Contributors

- [@B12Konsument](https://github.com/B12Konsument) — Project owner, hardware testing and validation
- [@codex](https://github.com/codex) — AI-assisted development, kernel integration, automation and documentation
