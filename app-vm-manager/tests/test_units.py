"""Fast checks that do not start any virtual machine."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bubbly import vm
from bubbly.tiles import TileError, load_tiles, parse_tile

REPO = Path(__file__).resolve().parents[2]
GOOD = {
    "id": "demo",
    "name": "Demo",
    "description": "A demo",
    "base-image": "text-apps",
    "command": "true",
}


class TileTests(unittest.TestCase):
    def test_defaults_are_the_safe_choice(self):
        tile = parse_tile(GOOD)
        self.assertEqual(tile.network, "none")
        self.assertEqual(tile.vcpus, 1)

    def test_bad_values_are_refused(self):
        bad = [
            {"id": "../../etc"},
            {"base-image": "/etc/passwd"},
            {"network": "bridge"},
            {"memory-mb": "lots"},
            {"memory-mb": True},
            {"vcpus": 0},
            {"color": "plaid"},
            {"description": "This text is too long to fit"},
            {"name": "Two\nlines"},
            {"command": " "},
            {"surprise": 1},
        ]
        for change in bad:
            with self.subTest(change), self.assertRaises(TileError):
                parse_tile({**GOOD, **change})

    def test_one_broken_file_does_not_hide_the_rest(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "demo.json").write_text(json.dumps(GOOD))
            Path(folder, "broken.json").write_text("{")
            tiles, problems = load_tiles(folder)
        self.assertEqual(list(tiles), ["demo"])
        self.assertEqual(len(problems), 1)
        self.assertIn("broken.json", problems[0])

    def test_every_tile_we_ship_is_valid(self):
        tiles, problems = load_tiles(REPO / "tile-launcher/tiles")
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(tiles), 6)


class CommandTests(unittest.TestCase):
    def command(self, **changes):
        tile = parse_tile({**GOOD, **changes})
        return vm.qemu_command(tile, "demo-0", Path("/run/x"), Path("/img"), False)

    def test_offline_tile_gets_no_network_card(self):
        self.assertNotIn("-netdev", self.command())
        self.assertIn("-netdev", self.command(network="nat"))

    def test_command_cannot_add_kernel_options(self):
        text = self.command(command="sh -c 'x' init=/bin/sh")
        self.assertNotIn("init=/bin/sh", " ".join(text))

    def test_qemu_sandbox_is_always_on(self):
        self.assertIn("-sandbox", self.command())


class MemoryTests(unittest.TestCase):
    def test_low_memory_gives_a_plain_message(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("text-apps.qcow2", "guest-vmlinuz", "guest-initramfs"):
                Path(folder, name).touch()
            paths = vm.Paths(Path(folder), Path(folder), Path(folder, "run"))
            manager = vm.VmManager(paths)
            with (
                mock.patch.object(vm, "available_memory_mb", return_value=50),
                mock.patch.object(vm.shutil, "which", return_value="/bin/true"),
                self.assertRaisesRegex(vm.VmError, "Close another app"),
            ):
                manager.start(parse_tile(GOOD))
            self.assertEqual(list(manager.vms_dir.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
