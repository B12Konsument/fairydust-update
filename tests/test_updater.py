"""Portable offline tests. All writes target temporary directories."""

import gzip
import json
import runpy
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1]
fd = runpy.run_path(str(SRC / "app/fairydust-update"))
G = fd["images"].__globals__
T = fd["Target"]("7.3.9.asahi1-1")


def u32(*args):
    return struct.pack(">" + str(len(args)) + "I", *args)


def synthetic_tree(port=b"USB-C Left-front"):
    names = bytearray()

    def pad(data):
        return data + bytes(-len(data) % 4)

    def prop(name, value):
        idx = len(names)
        names.extend(name.encode() + b"\0")
        return u32(3, len(value), idx) + pad(value)

    def node(name, *data):
        return u32(1) + pad(name.encode() + b"\0") + b"".join(data) + u32(2)

    data = node(
        "",
        prop("compatible", b"apple,j293\0apple,t8103\0"),
        node(
            "aliases",
            prop("dcpext", b"/soc/dcp@271c00000\0"),
            prop("sio", b"/soc/sio@236400000\0"),
            prop("atcphy1", b"/soc/phy@1\0"),
        ),
        node(
            "soc",
            node(
                "dcp@271c00000",
                prop("phandle", u32(10)),
                prop("status", b"okay\0"),
                prop("apple,connector-type", b"DP\0"),
                prop("apple,dptx-phy", u32(1)),
                prop("phys", u32(11, 6)),
            ),
            node("phy@1", prop("phandle", u32(11))),
            node(
                "i2c@235010000",
                node(
                    "usb-pd@3f",
                    node("connector", prop("label", port + b"\0"), prop("displayport", u32(10))),
                ),
            ),
        ),
    ) + u32(9)
    return (
        u32(
            0xD00DFEED,
            56 + len(names) + len(data),
            56,
            56 + len(data),
            40,
            17,
            16,
            0,
            len(names),
            len(data),
        )
        + bytes(16)
        + data
        + bytes(names)
    )


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        esp = home / "boot/efi/m1n1"
        esp.mkdir(parents=True)
        grub = home / "boot/grub"
        grub.mkdir()
        self.folder = home / "dtbs"
        self.folder.mkdir()
        self.dt = synthetic_tree()
        self.original = synthetic_tree(b"stock fixture")
        (self.folder / "t8103-j293.dtb").write_bytes(self.original)
        (home / "m1n1.bin").write_bytes(b"m1n1")
        (home / "u-boot-nodtb.bin").write_bytes(b"u-boot")
        suffix = gzip.compress(b"u-boot")
        self.stock = b"m1n1" + self.original + suffix
        self.test = b"m1n1" + self.dt + suffix
        (esp / "boot.bin").write_bytes(self.test)
        fake = patch.dict(
            G,
            ASAHI=home,
            BOOT=home / "boot",
            ESP=esp,
            MENU=grub / "custom.cfg",
            MARK=esp / "fairydust.on",
            BIN=esp / "boot.bin",
            RESCUE=esp / "stock-j293.bin",
            machine=lambda: ("esp-part-fixture", "root-fixture", "fat-fixture"),
            check_grub=lambda: None,
        )
        fake.start()
        self.addCleanup(fake.stop)
        sync = patch("os.sync")
        sync.start()
        self.addCleanup(sync.stop)

    def test_decisions(self):
        self.assertEqual(fd["plan"](True, True, True, True), "ok")
        self.assertEqual(fd["plan"](False, False, True, False), "build")
        for args in [
            (True, False, True, True),
            (True, True, False, True),
            (True, True, True, False),
        ]:
            self.assertEqual(fd["plan"](*args), "repair")

    def test_images(self):
        for img in (self.test, self.stock):
            self.assertEqual(fd["images"](img, self.folder, self.dt), (self.stock, self.test))

    def test_bad_image(self):
        for img in (b"wrong", self.test[:-5], self.stock.replace(b"stock", b"other")):
            with self.assertRaises((fd["Stop"], ValueError, EOFError, OSError)):
                fd["images"](img, self.folder, self.dt)

    def test_front(self):
        fd["validate_dtb"](self.dt)

    def test_wrong_port(self):
        with self.assertRaises(fd["Stop"]):
            fd["validate_dtb"](self.original)

    def test_repair_and_stock(self):
        fd["rescue_files"](self.stock)
        self.assertIn("esp-part-fixture", (G["ESP"] / "restore-macos.sh").read_text())
        self.assertIn(fd["sha"](self.stock), (G["ESP"] / "RECOVERY.txt").read_text())
        fd["publish"](T, self.stock, self.test)
        self.assertEqual(G["BIN"].read_bytes(), self.test)
        self.assertEqual(G["MARK"].read_text().strip(), fd["sha"](self.test))
        fd["stock_mode"](self.stock)
        self.assertFalse(G["MARK"].exists())
        self.assertEqual(G["BIN"].read_bytes(), self.stock)

    def test_interrupted(self):
        fd["rescue_files"](self.stock)
        fd["stock_mode"](self.stock)
        G["check_grub"] = lambda: fd["need"](False, "bad menu")
        with self.assertRaises(fd["Stop"]):
            fd["publish"](T, self.stock, self.test)
        self.assertFalse(G["MARK"].exists())
        self.assertEqual(G["BIN"].read_bytes(), self.stock)

    def test_future(self):
        future = fd["Target"]("7.3.10.asahi2-3")
        self.assertEqual(future.release, "7.3.10-2-3-ARCH-fairydust")
        self.assertEqual(future.pkg, "7.3.10.asahi2.fairydust11-3")
        for item in (
            b"Fairydust 7.3.10",
            b"root-fixture",
            b"fat-fixture",
            b"set timeout=2",
            b"set default=asahi-fairydust-j293",
        ):
            self.assertIn(item, future.menu())

    def test_bad_release(self):
        for v in ["main", "7.3.9.asahi1-1;echo", "7.3.9.asahi1-1/../"]:
            with self.assertRaises(fd["Stop"]):
                fd["Target"](v)

    def test_patch(self):
        self.assertIn(
            fd["digest"](SRC / "app/fairydust.patch"), (SRC / "app/PKGBUILD.in").read_text()
        )
        self.assertEqual(len(json.loads((SRC / "app/commits.json").read_text())), 11)
