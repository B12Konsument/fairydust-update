"""Model the first boot with temporary files and a simulated package transaction."""

import gzip
import runpy
import tarfile
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_updater import SRC, synthetic_tree


class FirstInstall(unittest.TestCase):
    def setUp(self):
        module = runpy.run_path(str(SRC / "tools/first-install"))
        self.tool = SimpleNamespace(**module)
        self.fd = fd = self.tool.fd
        self.t = t = fd.Target("7.3.9.asahi1-1")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        boot = home / "boot"
        esp = boot / "efi/m1n1"
        esp.mkdir(parents=True)
        (boot / "grub").mkdir()
        for name in ("grub/grub.cfg", "vmlinuz-linux-asahi", "initramfs-linux-asahi.img"):
            (boot / name).write_bytes(b"fixture")
        fd.BOOT = boot
        fd.ESP = esp
        fd.FD = boot / "fairydust"
        fd.STATE = home / "state"
        fd.MOD = home / "modules"
        fd.MENU = boot / "grub/custom.cfg"
        fd.PRESET = home / fd.PRESET.name
        fd.DTB = home / "share/t8103-j293.dtb"
        fd.BIN = esp / "boot.bin"
        fd.MARK = esp / "fairydust.on"
        fd.RESCUE = esp / "stock-j293.bin"
        fd.ASAHI = home
        dtbs = fd.MOD / t.stock / "dtbs"
        dtbs.mkdir(parents=True)
        original = synthetic_tree(b"stock")
        (dtbs / fd.DTB.name).write_bytes(original)
        (home / "m1n1.bin").write_bytes(b"m1n1")
        (home / "u-boot-nodtb.bin").write_bytes(b"uboot")
        suffix = gzip.compress(b"uboot")
        self.stock = b"m1n1" + original + suffix
        self.candidate = b"m1n1" + synthetic_tree() + suffix
        fd.BIN.write_bytes(self.stock)
        self.package = home / t.filename
        self.package.write_bytes(b"package")
        self.state = {"partition": "esp-fixture", "version": t.version}
        self.system = SimpleNamespace(release=t.stock)

        def archive(dest):
            with tarfile.open(dest / "boot.tar", "w") as tar:
                tar.add(boot, arcname="boot")

        def transaction(command, **kwargs):
            self.assertIn(command[0], ("pacman", "mkinitcpio", "depmod"))
            if command[0] == "pacman":
                self.assertEqual(command[1], "-U")
                self.assertTrue(fd.PRESET.exists())
                self.assertEqual(fd.RESCUE.read_bytes(), self.stock)
                self.assertFalse(fd.MARK.exists())
                fd.DTB.parent.mkdir()
                fd.DTB.write_bytes(synthetic_tree())
                (fd.MOD / t.release).mkdir()
                (fd.MOD / t.release / "vmlinuz").write_bytes(b"kernel")

        fd.archive_boot = archive
        fd.machine = lambda: ("esp-fixture", "root-fixture", "fat-fixture")
        fd.check_installed = lambda target: None
        fd.check_grub = lambda: None
        fd.previous_package = lambda target: fd.STATE / "packages" / target.filename
        fd.snapshot = lambda: (None, None, None, None, "ok")
        fd.images.__globals__.update(vars(fd))
        tool = self.tool.stage.__globals__
        tool.update(
            BACKUP=fd.STATE / "first-install",
            clean_start=lambda target: (self.state.copy(), self.stock),
            baseline=lambda target: self.state,
            package_images=lambda *args: (
                {"dtb": fd.sha(synthetic_tree()), "image": fd.sha(b"kernel")},
                self.candidate,
            ),
            sp=SimpleNamespace(run=transaction),
            os=SimpleNamespace(sync=lambda: None, uname=lambda: self.system),
        )
        for mock in (patch("os.sync"), patch("builtins.print")):
            mock.start()
            self.addCleanup(mock.stop)

    def stage(self):
        with patch("builtins.input", return_value="y"):
            self.tool.stage(self.t, self.package, self.fd.digest(self.package))

    def activate(self):
        with patch("builtins.input", return_value="TEST"):
            self.tool.select(self.t, "test")

    def test_trial_and_promotion(self):
        self.stage()
        fd = self.fd
        self.assertEqual(fd.BIN.read_bytes(), self.stock)
        self.assertFalse(fd.MARK.exists())
        self.assertIn(b"set timeout=12", fd.MENU.read_bytes())
        self.assertNotIn(b"set default", fd.MENU.read_bytes())
        self.activate()
        self.assertEqual(fd.BIN.read_bytes(), self.candidate)
        with self.assertRaises(fd.Stop):
            self.tool.select(self.t, "promote")
        self.system.release = self.t.release
        with patch("builtins.input", return_value="yes"):
            self.tool.select(self.t, "promote")
        self.assertEqual(fd.MENU.read_bytes(), self.t.menu())
        self.tool.select(self.t, "stock")
        self.assertFalse(fd.MARK.exists())
        self.assertEqual(fd.BIN.read_bytes(), self.stock)

    def test_bad_hash(self):
        with self.assertRaises(self.fd.Stop):
            self.tool.stage(self.t, self.package, "0" * 64)
        self.assertFalse(self.fd.STATE.exists())

    def test_damaged_rescue_copy(self):
        self.stage()
        self.fd.RESCUE.write_bytes(b"bad")
        with self.assertRaises(self.fd.Stop):
            self.activate()
        self.assertEqual(self.fd.BIN.read_bytes(), self.stock)

    def test_stale_backup(self):
        self.stage()
        self.state["version"] = "newer"
        with self.assertRaises(self.fd.Stop):
            self.activate()
        self.assertFalse(self.fd.MARK.exists())

    def test_changed_preset(self):
        self.stage()
        self.fd.PRESET.write_text("changed")
        with self.assertRaises(self.fd.Stop):
            self.activate()
        self.assertEqual(self.fd.BIN.read_bytes(), self.stock)

    def test_cancel_activation(self):
        self.stage()
        with patch("builtins.input", return_value=""), self.assertRaises(self.fd.Stop):
            self.tool.select(self.t, "test")
        self.assertEqual(self.fd.BIN.read_bytes(), self.stock)

    def test_marker_write_failure(self):
        self.stage()
        write = self.fd.atomic

        def fail_marker(path, *args):
            if path == self.fd.MARK:
                raise OSError("marker failed")
            write(path, *args)

        self.fd.atomic = fail_marker
        with self.assertRaises(OSError):
            self.activate()
        self.assertEqual(self.fd.BIN.read_bytes(), self.stock)
        self.assertFalse(self.fd.MARK.exists())

    def test_failed_promotion(self):
        self.stage()
        self.activate()
        self.system.release = self.t.release
        self.fd.snapshot = lambda: (None, None, None, None, "repair")
        with patch("builtins.input", return_value="yes"), self.assertRaises(self.fd.Stop):
            self.tool.select(self.t, "promote")
        self.assertEqual(self.fd.MENU.read_bytes(), self.tool.trial_menu(self.t))
