# Keeping Fairydust up to date

[Start here](../README.md) · [First installation](first-install.md) · [Recovery](recovery.md)

## Routine updates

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

When the check reports code 2, the installed updater can either repair a boot image or build a replacement package. To proceed, run

```bash
fairydust-update
fairydust-update --check
```

Reboot only after successful verification. Then use `uname -r` to confirm that the new release is running. On a failed patch or build, review the error. If the stock boot configuration still validates, use `fairydust-update --stock` to select stock before rebooting. If that also fails, follow [Recovery](recovery.md).

A system update supplies the new stock kernel and headers. The local updater rebuilds the kernel using its own reviewed patch. It does not update its own code from GitHub. Pulling this repository changes only the checkout. If upstream changes block a build, wait for a reviewed port or investigate the differences before replacing the installed updater. Never bypass source checks.

## Install the updater once

Use this after [promoting a successful test](first-install.md#6-make-fairydust-the-default). If `command -v fairydust-update` already finds the updater, skip to [Routine updates](#routine-updates). From the repository directory, run the following as your regular user. Continue only if the check exits with 0.

```bash
./app/fairydust-update --check
./install.sh
fairydust-update --check
```

The installer audits the current setup. It asks for confirmation, checks the rollback package and boot layout with sudo, and refuses to overwrite an existing installation. It installs the app under `/usr/local/lib/fairydust-update/`, a symlink in `/usr/local/bin/` and a hook at `/etc/pacman.d/hooks/99-fairydust-update.hook`. It does not install a kernel.

### Optional KDE notifications

With systemd user services, libnotify and Konsole, run these commands as the desktop user.

```bash
systemctl --user link /usr/local/lib/fairydust-update/fairydust-update.{service,path}
systemctl --user daemon-reload
systemctl --user enable --now fairydust-update.path
```

The pacman hook touches `/run/fairydust-update.pending` after transactions affecting kernel device trees or Asahi boot files. A user service waits for the pacman lock to clear and checks whether to offer a terminal. Arch-Update itself stays unchanged. Notifications can be missed, especially outside a desktop session. Finish **all** update transactions and defer any reboot prompt before running the updater.
