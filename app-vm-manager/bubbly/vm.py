"""Start, track and destroy app virtual machines.

Each app gets its own QEMU process and its own temporary disk. The disk is a
thin layer on top of a shared, read-only base image, so throwing it away
returns the app to a clean state.
"""

import base64
import json
import os
import shutil
import signal
import stat
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

MAX_VMS = 32
# Every VM slot gets its own user ID when BubblyVM runs as root, so one QEMU
# process cannot read another one's files even if an app breaks out of its VM.
FIRST_VM_UID = 40000
# Left free for the host itself when deciding whether another app fits.
HOST_RESERVE_MB = 96

REPO = Path(__file__).resolve().parents[2]


class VmError(Exception):
    """An app could not be started. The message is safe to show to users."""


@dataclass(frozen=True)
class Paths:
    images: Path
    tiles: Path
    run: Path

    @classmethod
    def detect(cls):
        """Use the installed locations, or the source tree during development."""
        installed = Path("/usr/share/bubbly/images")
        if installed.is_dir():
            images, tiles = installed, Path("/etc/bubbly/tiles")
        else:
            images, tiles = REPO / "build/out/images", REPO / "tile-launcher/tiles"
        if os.geteuid() == 0:
            run = Path("/run/bubbly")
        else:
            base = os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/bubbly-{os.getuid()}"
            run = Path(base) / "bubbly"
        return cls(
            Path(os.environ.get("BUBBLY_IMAGES", images)),
            Path(os.environ.get("BUBBLY_TILES", tiles)),
            Path(os.environ.get("BUBBLY_RUN", run)),
        )


def available_memory_mb():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0


def kvm_ready():
    return os.access("/dev/kvm", os.R_OK | os.W_OK)


def qemu_command(tile, vm_id, vm_dir, images, use_kvm, size=(80, 24)):
    """Build the full QEMU command line for one app."""
    columns, rows = size
    command = base64.b64encode(tile.command.encode()).decode()
    kernel_args = (
        "console=ttyS0 quiet loglevel=4 panic=-1 "
        f"bubbly.app={tile.id} bubbly.net={tile.network} "
        f"bubbly.cols={columns} bubbly.rows={rows} bubbly.cmd={command}"
    )
    args = ["qemu-system-x86_64", "-nodefaults", "-no-user-config"]
    args += ["-name", f"bubbly-{vm_id}", "-no-reboot", "-display", "none"]
    args += ["-machine", "q35,usb=off,vmport=off", "-cpu", "max"]
    if use_kvm:
        args += ["-accel", "kvm"]
    args += ["-accel", "tcg"]
    args += ["-smp", str(tile.vcpus), "-m", f"{tile.memory_mb}M"]
    args += ["-kernel", str(images / "guest-vmlinuz")]
    args += ["-initrd", str(images / "guest-initramfs"), "-append", kernel_args]
    # cache=unsafe is fine here: this disk is deleted when the app closes.
    args += [
        "-drive",
        f"if=none,id=disk,file={vm_dir}/disk.qcow2,format=qcow2,"
        "cache=unsafe,discard=unmap",
        "-device",
        "virtio-blk-pci,drive=disk",
    ]
    args += [
        "-chardev",
        f"socket,id=screen,path={vm_dir}/screen.sock,server=on,wait=off",
        "-device",
        "virtio-serial-pci",
        "-device",
        "virtconsole,chardev=screen",
    ]
    args += ["-serial", f"file:{vm_dir}/boot.log"]
    # Memory the app stops using is handed back to the host automatically.
    args += ["-device", "virtio-balloon-pci,free-page-reporting=on"]
    args += ["-device", "virtio-rng-pci"]
    if tile.network == "nat":
        args += ["-netdev", "user,id=net", "-device"]
        args += ["virtio-net-pci,netdev=net,romfile="]
    # Note in qemu.log why the VM turned off, for crash reports.
    args += ["-trace", "qemu_system_shutdown_request"]
    args += [
        "-sandbox",
        "on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny",
    ]
    return args


def _pid_is_vm(pid, vm_id):
    try:
        words = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    except OSError:
        return False
    return f"bubbly-{vm_id}".encode() in words


def _read_log(path, limit=20000):
    """Read the end of a log. The VM owns some logs, so never follow its links."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return ""
    with open(descriptor, "rb") as log:
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode):
            return ""
        log.seek(max(0, details.st_size - limit))
        return log.read(limit).decode("utf-8", "replace")


class Vm:
    """One running app."""

    def __init__(self, tile, vm_id, directory, process):
        self.tile = tile
        self.id = vm_id
        self.directory = directory
        self.process = process

    @property
    def screen(self):
        return self.directory / "vm/screen.sock"

    def running(self):
        return self.process.poll() is None

    def died_before_starting(self):
        """True if the VM ended before the app inside it began.

        Nothing the user did can be lost at that point, so trying again is safe.
        """
        started = _read_log(self.directory / "vm/boot.log")
        return not self.running() and "BubblyVM guest:" not in started

    def crash_report(self):
        """What went wrong, or "" if the app ended normally."""
        started = _read_log(self.directory / "vm/boot.log")
        if "BubblyVM guest: app ended with code" in started:
            return ""
        return (
            f"{self.id} stopped unexpectedly, exit code {self.process.poll()}\n"
            f"{_read_log(self.directory / 'qemu.log')}\n{started}\n"
        )

    def close(self):
        """Stop the VM and delete everything it wrote."""
        if self.running():
            self.process.terminate()
            try:
                self.process.wait(5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        shutil.rmtree(self.directory, ignore_errors=True)


class VmManager:
    def __init__(self, paths=None):
        self.paths = paths or Paths.detect()
        self.vms_dir = self.paths.run / "vms"
        self.vms_dir.mkdir(parents=True, exist_ok=True, mode=0o755)

    def _claim_slot(self):
        for slot in range(MAX_VMS):
            directory = self.vms_dir / str(slot)
            try:
                directory.mkdir(mode=0o711)  # mkdir is atomic, so no lock needed
                return slot, directory
            except FileExistsError:
                continue
        raise VmError(f"{MAX_VMS} apps are already open. Close one and try again.")

    def _check_ready(self, tile):
        base = self.paths.images / f"{tile.base_image}.qcow2"
        needed = [base]
        needed += [self.paths.images / n for n in ("guest-vmlinuz", "guest-initramfs")]
        for path in needed:
            if not path.is_file():
                raise VmError(f"{tile.name} cannot start: {path} is missing.")
        for program in ("qemu-system-x86_64", "qemu-img"):
            if not shutil.which(program):
                raise VmError(f"{tile.name} cannot start: {program} is not installed.")
        free = available_memory_mb()
        if free < tile.memory_mb + HOST_RESERVE_MB:
            raise VmError(
                f"Not enough free memory for {tile.name}. It needs "
                f"{tile.memory_mb + HOST_RESERVE_MB} MB and {free} MB is free. "
                "Close another app and try again."
            )
        return base

    def start(self, tile, size=(80, 24)):
        self.sweep()
        base = self._check_ready(tile)
        slot, directory = self._claim_slot()
        vm_id = f"{tile.id}-{slot}"
        try:
            process = self._spawn(tile, vm_id, slot, directory, base, size)
        except BaseException:
            shutil.rmtree(directory, ignore_errors=True)
            raise
        return Vm(tile, vm_id, directory, process)

    def _spawn(self, tile, vm_id, slot, directory, base, size):
        # Only "vm" belongs to the VM's own user. Our records stay outside it, so
        # a hijacked QEMU process cannot tamper with them.
        vm_dir = directory / "vm"
        vm_dir.mkdir(mode=0o700)
        disk = vm_dir / "disk.qcow2"
        created = subprocess.run(
            ["qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2"]
            + ["-b", str(base.resolve()), str(disk)],
            capture_output=True,
            text=True,
        )
        if created.returncode:
            raise VmError(f"Could not create a disk: {created.stderr.strip()}")

        identity = {}
        if os.geteuid() == 0:
            uid = FIRST_VM_UID + slot
            os.chown(disk, uid, uid)
            os.chown(vm_dir, uid, uid)
            groups = [os.stat("/dev/kvm").st_gid] if os.path.exists("/dev/kvm") else []
            identity = {"user": uid, "group": uid, "extra_groups": groups}

        with open(directory / "qemu.log", "wb") as log:
            process = subprocess.Popen(
                qemu_command(
                    tile, vm_id, vm_dir, self.paths.images, kvm_ready(), size
                ),
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                start_new_session=True,
                **identity,
            )
        state = {
            "id": vm_id,
            "tile": tile.id,
            "name": tile.name,
            "pid": process.pid,
            "memory-mb": tile.memory_mb,
            "network": tile.network,
            "started": int(time.time()),
        }
        try:
            (directory / "state.json").write_text(json.dumps(state))
            self._wait_for_screen(process, directory)
        except BaseException:
            process.kill()
            process.wait()
            raise
        return process

    @staticmethod
    def _wait_for_screen(process, directory, seconds=20):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if process.poll() is not None:
                reason = (directory / "qemu.log").read_text("utf-8", "replace").strip()
                raise VmError(f"The virtual machine stopped right away: {reason}")
            if (directory / "vm/screen.sock").exists():
                return
            time.sleep(0.02)
        raise VmError("The virtual machine did not respond in time.")

    def list(self):
        """Every app that is really running, including ones we did not start."""
        found = []
        for path in sorted(self.vms_dir.glob("*/state.json")):
            try:
                state = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if _pid_is_vm(state["pid"], state["id"]):
                found.append(state)
        return found

    def stop(self, vm_id):
        for state in self.list():
            if state["id"] == vm_id:
                os.kill(state["pid"], signal.SIGTERM)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline and _pid_is_vm(state["pid"], vm_id):
                    time.sleep(0.05)
                if _pid_is_vm(state["pid"], vm_id):
                    os.kill(state["pid"], signal.SIGKILL)
                    time.sleep(0.2)
                self.sweep()
                return True
        return False

    def sweep(self):
        """Delete disks left behind by a crash or power cut."""
        for directory in self.vms_dir.iterdir():
            state_file = directory / "state.json"
            try:
                state = json.loads(state_file.read_text())
                stale = not _pid_is_vm(state["pid"], state["id"])
            except (OSError, ValueError, KeyError):
                # Another launcher may be setting this slot up right now.
                try:
                    stale = time.time() - directory.stat().st_mtime > 60
                except OSError:
                    continue
            if stale:
                shutil.rmtree(directory, ignore_errors=True)
