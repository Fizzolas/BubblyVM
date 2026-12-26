"""Checks BubblyVM's promises using real virtual machines.

Build the app images first: sudo storage/tools/build-text-apps.sh
"""

import hashlib
import os
import shutil
import socket
import tempfile
import time
import unittest
from pathlib import Path

from bubbly.tiles import load_tiles, parse_tile
from bubbly.vm import FIRST_VM_UID, REPO, Paths, VmManager

IMAGES = Paths.detect().images
# Words that prove each tile opened the right app.
FIRST_WORDS = {
    "calculator": "Type a sum",
    "files": "Quit",
    "nethack": "NetHack",
    "notes": "GNU nano",
    "terminal": "$ ",
    "web": "BubblyVM Web",
}
TIMEOUT = 180  # Generous, because VMs are slow on machines without KVM.


def make_tile(command, network="none"):
    return parse_tile(
        {
            "id": "test",
            "name": "Test",
            "description": "Test app",
            "base-image": "text-apps",
            "command": command,
            "memory-mb": 128,
            "network": network,
        }
    )


class Screen:
    """Reads what an app prints."""

    def __init__(self, vm):
        self.vm = vm
        self.text = ""
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.connect(str(vm.screen))
        self.socket.settimeout(0.5)

    def wait_for(self, words):
        deadline = time.monotonic() + TIMEOUT
        while words not in self.text:
            if time.monotonic() > deadline:
                log = (self.vm.directory / "vm/boot.log").read_text("utf-8", "replace")
                raise AssertionError(f"No {words!r}. Screen: {self.text!r} Log: {log}")
            try:
                data = self.socket.recv(4096)
            except TimeoutError:
                continue
            if not data and words not in self.text:
                raise AssertionError(f"VM ended without {words!r}: {self.text!r}")
            self.text += data.decode("utf-8", "replace")
        return self.text


@unittest.skipUnless((IMAGES / "text-apps.qcow2").is_file(), "app images not built")
class RealVmTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        os.chmod(folder.name, 0o755)
        images = IMAGES
        if os.geteuid() == 0:
            # Each VM then runs as its own user, which may not be able to look
            # inside the developer's home folder. An installed copy has no such limit.
            images = Path(folder.name) / "images"
            shutil.copytree(IMAGES, images)
        self.manager = VmManager(Paths(images, Path(folder.name), Path(folder.name)))

    def start(self, command, network="none"):
        vm = self.manager.start(make_tile(command, network))
        self.addCleanup(vm.close)
        screen = Screen(vm)
        self.addCleanup(screen.socket.close)
        return vm, screen

    def leftovers(self):
        return list(self.manager.vms_dir.iterdir())

    def test_every_tile_opens_its_app(self):
        tiles, _ = load_tiles(REPO / "tile-launcher/tiles")
        self.assertEqual(tiles.keys(), FIRST_WORDS.keys())
        for tile_id, tile in tiles.items():
            with self.subTest(tile_id):
                vm = self.manager.start(tile)
                self.addCleanup(vm.close)
                screen = Screen(vm)
                self.addCleanup(screen.socket.close)
                screen.wait_for(FIRST_WORDS[tile_id])
                vm.close()

    def test_every_launch_starts_clean(self):
        base = IMAGES / "text-apps.qcow2"
        before = hashlib.sha256(base.read_bytes()).hexdigest()
        command = (
            "[ -e ~/virus ] && echo INFECTED || echo CLEAN; "
            "echo bad > ~/virus && sync && echo SAVED; sleep 999"
        )
        for _ in range(2):
            vm, screen = self.start(command)
            text = screen.wait_for("SAVED")
            self.assertIn("CLEAN", text)
            self.assertNotIn("INFECTED", text)
            vm.close()
            self.assertEqual(self.leftovers(), [])
        self.assertEqual(hashlib.sha256(base.read_bytes()).hexdigest(), before)

    def test_two_apps_are_separate(self):
        command = "echo mine > ~/{0}; ls ~ | tr '\\n' ' '; echo LISTED; sleep 999"
        first, first_screen = self.start(command.format("alpha"))
        second, second_screen = self.start(command.format("beta"))
        self.assertNotIn("beta", first_screen.wait_for("LISTED"))
        self.assertNotIn("alpha", second_screen.wait_for("LISTED"))
        self.assertEqual(len(self.manager.list()), 2)
        if os.geteuid() == 0:
            owners = {os.stat(f"/proc/{v.process.pid}").st_uid for v in (first, second)}
            self.assertEqual(owners, {FIRST_VM_UID, FIRST_VM_UID + 1})
            self.assertEqual(os.stat(first.directory).st_uid, 0)

    def test_network_only_when_the_tile_allows_it(self):
        command = "ls /sys/class/net | tr '\\n' ' '; ip -4 addr; echo LISTED; sleep 999"
        _, offline = self.start(command)
        self.assertNotIn("eth0", offline.wait_for("LISTED"))
        _, online = self.start(command, network="nat")
        self.assertIn("10.0.2.15", online.wait_for("LISTED"))

    @unittest.skipUnless(os.environ.get("BUBBLY_TEST_INTERNET"), "internet test is off")
    def test_secure_websites_work(self):
        command = "wget -T 20 -qO- https://example.com | grep -o -m1 'Example Domain'"
        _, screen = self.start(f"{command}; echo DONE; sleep 999", network="nat")
        self.assertIn("Example Domain", screen.wait_for("DONE"))

    def test_app_is_not_administrator_in_its_vm(self):
        _, screen = self.start("echo user=$(id -un); sleep 999")
        self.assertIn("user=app", screen.wait_for("user=app"))

    def test_vm_turns_off_when_the_app_ends(self):
        vm, _ = self.start("true")
        vm.process.wait(TIMEOUT)
        self.assertEqual(vm.crash_report(), "")
        self.assertFalse(vm.died_before_starting())

    def test_a_crash_is_reported(self):
        vm, screen = self.start("echo READY; sleep 999")
        screen.wait_for("READY")
        vm.process.kill()
        vm.process.wait()
        self.assertIn("stopped unexpectedly", vm.crash_report())
        self.assertFalse(vm.died_before_starting())

    def test_an_early_death_is_recognized(self):
        vm, _ = self.start("echo READY; sleep 999")
        self.assertFalse(vm.died_before_starting())
        vm.process.kill()
        vm.process.wait()
        self.assertTrue(vm.died_before_starting())

    def test_crash_leftovers_are_erased(self):
        vm, screen = self.start("echo READY; sleep 999")
        screen.wait_for("READY")
        vm.process.kill()
        vm.process.wait()
        self.assertEqual(len(self.leftovers()), 1)
        self.manager.sweep()
        self.assertEqual(self.leftovers(), [])

    def test_stop_by_id(self):
        vm, _ = self.start("sleep 999")
        self.assertTrue(self.manager.stop(vm.id))
        self.assertFalse(self.manager.stop(vm.id))


if __name__ == "__main__":
    unittest.main()
