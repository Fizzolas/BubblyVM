#!/usr/bin/env python3
"""Start the finished BubblyVM image in a test computer and use it like a person.

It waits for the tiles, opens the Calculator, does a sum, switches away and
back, closes the app, checks that its virtual machine was erased, and shuts down.

usage: boot-image.py [--uefi] [--log FILE] [--screenshot FILE] [ISO]
Needs QEMU and python3-pexpect (plus ovmf for --uefi).
"""

import argparse
import json
import os
import shutil
import socket
import sys
import tempfile
import time
from pathlib import Path

import pexpect

REPO = Path(__file__).resolve().parents[2]
UEFI_FIRMWARE = (
    ("/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_VARS_4M.fd"),
    ("/usr/share/OVMF/OVMF_CODE.fd", "/usr/share/OVMF/OVMF_VARS.fd"),
)


def take_screenshot(monitor, target):
    """Save what the main display shows (not the serial line)."""
    with socket.socket(socket.AF_UNIX) as link:
        link.connect(monitor)
        stream = link.makefile("rw")
        stream.readline()
        for command in (
            {"execute": "qmp_capabilities"},
            {
                "execute": "screendump",
                "arguments": {"filename": str(target), "format": "png"},
            },
        ):
            stream.write(json.dumps(command) + "\n")
            stream.flush()
            reply = json.loads(stream.readline())
            while "event" in reply:
                reply = json.loads(stream.readline())
            if "error" in reply:
                raise SystemExit(f"Screenshot failed: {reply['error']['desc']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("iso", nargs="?", default=REPO / "build/out/bubblyvm.iso")
    parser.add_argument("--uefi", action="store_true", help="boot like a newer PC")
    parser.add_argument("--log", type=Path, help="save everything on the screen here")
    parser.add_argument("--screenshot", type=Path, help="save the tile screen here")
    options = parser.parse_args()

    fast = os.access("/dev/kvm", os.R_OK | os.W_OK)
    patience = 180 if fast else 1500
    folder = tempfile.TemporaryDirectory()
    monitor = f"{folder.name}/monitor.sock"
    args = ["-m", "2048", "-smp", "2", "-machine", "q35", "-no-reboot"]
    args += ["-accel", "kvm", "-cpu", "host"] if fast else ["-accel", "tcg", "-cpu", "max"]
    args += ["-cdrom", str(options.iso), "-nic", "user,model=e1000e"]
    args += ["-display", "none", "-serial", "chardev:serial"]
    # signal=off: otherwise Ctrl+\\ would stop the test computer, not reach BubblyVM.
    args += ["-chardev", "stdio,id=serial,signal=off"]
    args += ["-qmp", f"unix:{monitor},server=on,wait=off"]
    if options.uefi:
        for code, variables in UEFI_FIRMWARE:
            if Path(code).is_file():
                break
        else:
            sys.exit("UEFI firmware not found. Install the 'ovmf' package.")
        shutil.copyfile(variables, f"{folder.name}/vars.fd")
        args += ["-drive", f"if=pflash,format=raw,readonly=on,file={code}"]
        args += ["-drive", f"if=pflash,format=raw,file={folder.name}/vars.fd"]

    started = time.monotonic()

    def reached(label):
        print(f"{time.monotonic() - started:6.1f} s  {label}", flush=True)

    print(f"Booting with {'KVM' if fast else 'no KVM (slow)'}")
    log = open(options.log or os.devnull, "w", encoding="utf-8")
    computer = pexpect.spawn(
        "qemu-system-x86_64", args, timeout=patience, encoding="utf-8",
        codec_errors="replace", dimensions=(24, 80), logfile=log,
    )
    try:
        computer.expect("Starting BubblyVM")
        reached("Host system started")
        failed = []
        while computer.expect([r"\[FAIL\] ([^\r\n]*)", "Every tile opens"]) == 0:
            failed.append(computer.match.group(1))
        computer.expect("Calculator")
        reached("Tile screen shown")
        for line in failed:
            print(f"         Startup note: {line}")
        # Test computers often cannot offer virtualization. Apps still work.
        serious = [line for line in failed if "KVM" not in line]
        if serious:
            sys.exit(f"Startup reported problems: {serious}")
        if options.screenshot:
            time.sleep(3)
            take_screenshot(monitor, options.screenshot.resolve())

        # Calculator is the first tile, so it is already selected.
        computer.send("\r")
        computer.expect("in its own virtual machine")
        if computer.expect(["Type a sum", "stopped unexpectedly"]):
            sys.exit("Calculator's virtual machine crashed while starting.")
        if "in its own virtual machine" in computer.before:
            print("         Note: Calculator's first VM died early. The second one worked.")
        reached("Calculator running in its own VM")
        computer.send("6*7\r")
        computer.expect(r"\b42\b")
        reached("6*7 = 42")
        computer.send("\x1c")
        computer.expect("is still running")
        reached("Back at the tiles, Calculator still running")
        computer.send("\r")
        computer.expect(r"\b42\b")
        reached("Calculator's screen came back")
        computer.send("\x1d")
        computer.expect("virtual machine was erased")
        reached("Calculator closed and erased")
        computer.send("q")
        computer.expect("shut down")
        computer.send("s")
        computer.expect(pexpect.EOF)
        reached("Shut down")
    except (pexpect.TIMEOUT, pexpect.EOF) as problem:
        print(f"Last thing on the screen: {(computer.before or '')[-1500:]!r}")
        sys.exit(f"The image did not finish the test: {type(problem).__name__}")
    finally:
        computer.close(force=True)
        log.close()
        folder.cleanup()
    print("PASSED")


if __name__ == "__main__":
    main()
