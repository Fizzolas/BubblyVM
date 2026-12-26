"""The `bubbly` command."""

import argparse
import shutil
import subprocess
import sys

from .console import Console
from .launcher import run_launcher
from .tiles import load_tiles
from .vm import VmError, VmManager, available_memory_mb, kvm_ready


def show_tiles(manager):
    tiles, problems = load_tiles(manager.paths.tiles)
    for tile in tiles.values():
        print(f"{tile.id:14} {tile.name:14} {tile.description}")
    for problem in problems:
        print(f"Problem: {problem}", file=sys.stderr)
    return 1 if problems else 0


def run_tile(manager, tile_id):
    tiles, _ = load_tiles(manager.paths.tiles)
    if tile_id not in tiles:
        print(f"No tile called '{tile_id}'. Try: bubbly tiles", file=sys.stderr)
        return 1
    size = shutil.get_terminal_size()
    for attempt in range(2):
        vm = manager.start(tiles[tile_id], (size.columns, size.lines))
        try:
            console = Console(vm)
            result = console.attach()
            console.disconnect()
            report = vm.crash_report() if result == "ended" else ""
            retry = attempt == 0 and result == "ended" and vm.died_before_starting()
        finally:
            vm.close()
        if not retry:
            break
    if report:
        print(report, file=sys.stderr)
    return 1 if report else 0


def show_running(manager):
    running = manager.list()
    if not running:
        print("No apps are running.")
    for state in running:
        print(
            f"{state['id']:18} {state['name']:14} "
            f"{state['memory-mb']} MB   network: {state['network']}"
        )
    return 0


def check_system(manager):
    tiles, problems = load_tiles(manager.paths.tiles)
    images = manager.paths.images
    checks = [
        ("QEMU installed", bool(shutil.which("qemu-system-x86_64")), True),
        ("App images found", (images / "guest-vmlinuz").is_file(), True),
        (f"Tiles found: {len(tiles)}", bool(tiles) and not problems, True),
        ("KVM available (apps start fast)", kvm_ready(), False),
        (f"Free memory: {available_memory_mb()} MB", available_memory_mb() > 384, False),
    ]
    healthy = True
    for label, passed, required in checks:
        print(f"[{'ok' if passed else 'FAIL' if required else 'warn'}] {label}")
        healthy = healthy and (passed or not required)
    for problem in problems:
        print(f"       {problem}")
    return 0 if healthy else 1


def main():
    parser = argparse.ArgumentParser(
        prog="bubbly", description="Run every app in its own throwaway VM."
    )
    parser.add_argument("--power-menu", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--notice", default="", help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("tiles", help="list the apps you can open")
    commands.add_parser("ps", help="list the apps that are running")
    commands.add_parser("doctor", help="check that this computer is ready")
    run = commands.add_parser("run", help="open one app")
    run.add_argument("tile")
    stop = commands.add_parser("stop", help="close one app and erase its VM")
    stop.add_argument("id", help="the id shown by 'bubbly ps'")
    options = parser.parse_args()

    manager = VmManager()
    try:
        if options.command == "tiles":
            return show_tiles(manager)
        if options.command == "ps":
            return show_running(manager)
        if options.command == "doctor":
            return check_system(manager)
        if options.command == "run":
            return run_tile(manager, options.tile)
        if options.command == "stop":
            if manager.stop(options.id):
                return 0
            print(f"'{options.id}' is not running.", file=sys.stderr)
            return 1
        choice = run_launcher(manager, options.power_menu, options.notice)
        if choice in ("poweroff", "reboot"):
            return subprocess.call([choice])
        return 0
    except VmError as error:
        print(error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
