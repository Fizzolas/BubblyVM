"""The tile screen: pick a tile, and its app opens in a new VM."""

import curses
import os
import shutil

from .console import Console
from .tiles import TEXT_LIMIT, load_tiles
from .vm import VmError, available_memory_mb, kvm_ready

TILE_WIDTH, TILE_HEIGHT = TEXT_LIMIT + 4, 6
TOP = 3
HELP = "Arrows: move   Enter: open   X: close app   Q: quit"
HELP_IN_APP = "Inside an app:  Ctrl+] closes it   Ctrl+\\ returns here"


class Launcher:
    def __init__(self, manager, power_menu=False, notice=""):
        self.manager = manager
        self.power_menu = power_menu
        found, self.problems = load_tiles(manager.paths.tiles)
        self.tiles = list(found.values())
        self.open_apps = {}  # tile id -> (Vm, Console)
        self.selected = 0
        self.message = self.problems[0] if self.problems else notice

    def run(self):
        """Loop between the tile screen and apps. Returns the exit choice."""
        try:
            while True:
                action, tile = curses.wrapper(self._tile_screen)
                if action == "open":
                    self._open(tile)
                else:
                    return action
        finally:
            for tile_id in list(self.open_apps):
                self._close(tile_id)

    # ---- apps -------------------------------------------------------------

    def _open(self, tile):
        self.message = ""
        if tile.id not in self.open_apps and not self._start(tile):
            return
        vm, console = self.open_apps[tile.id]
        result = console.attach()
        if result == "ended" and vm.died_before_starting():
            self._finish(tile.id)  # Saves the crash report.
            if not self._start(tile):
                return
            result = self.open_apps[tile.id][1].attach()
        if result == "tiles":
            self.message = f"{tile.name} is still running."
        elif result == "ended":
            self._finish(tile.id)
        else:
            self._close(tile.id)
            self.message = f"{tile.name} closed. Its virtual machine was erased."

    def _start(self, tile):
        """Start a tile's VM. On failure, explain it on the tile screen."""
        size = shutil.get_terminal_size()
        try:
            vm = self.manager.start(tile, (size.columns, size.lines))
        except VmError as error:
            self.message = str(error)
            return False
        try:
            self.open_apps[tile.id] = (vm, Console(vm))
        except OSError as error:
            vm.close()
            self.message = f"{tile.name} could not open: {error}"
            return False
        return True

    def _close(self, tile_id):
        vm, console = self.open_apps.pop(tile_id)
        vm.close()
        console.disconnect()

    def _finish(self, tile_id):
        """Clean up after an app that ended by itself, and say if it crashed."""
        vm, _ = self.open_apps[tile_id]
        report = vm.crash_report()
        self._close(tile_id)
        self.message = f"{vm.tile.name} ended. Its virtual machine was erased."
        if report:
            log = self.manager.paths.run / "last-crash.log"
            log.write_text(report, "utf-8")
            self.message = f"{vm.tile.name} stopped unexpectedly. Details: {log}"

    def _drop_ended(self):
        for tile_id, (vm, _) in list(self.open_apps.items()):
            if not vm.running():
                self._finish(tile_id)

    # ---- drawing ----------------------------------------------------------

    def _tile_screen(self, screen):
        curses.curs_set(0)
        curses.start_color()
        white = curses.COLOR_WHITE
        pairs = {}
        for number, name in enumerate(
            ("blue", "green", "cyan", "red", "magenta", "yellow"), 1
        ):
            curses.init_pair(number, white, getattr(curses, f"COLOR_{name.upper()}"))
            pairs[name] = curses.color_pair(number)
        screen.timeout(1000)

        while True:
            self._drop_ended()
            columns = self._draw(screen, pairs)
            key = screen.getch()
            count = len(self.tiles)
            if key in (ord("q"), ord("Q")):
                choice = self._power_screen(screen) if self.power_menu else "quit"
                if choice:
                    return choice, None
            elif not count:
                continue
            elif key == curses.KEY_RIGHT:
                self.selected = min(self.selected + 1, count - 1)
            elif key == curses.KEY_LEFT:
                self.selected = max(self.selected - 1, 0)
            elif key == curses.KEY_DOWN and self.selected + columns < count:
                self.selected += columns
            elif key == curses.KEY_UP and self.selected >= columns:
                self.selected -= columns
            elif key in (curses.KEY_ENTER, 10, 13):
                return "open", self.tiles[self.selected]
            elif key in (ord("x"), ord("X")):
                tile = self.tiles[self.selected]
                if tile.id in self.open_apps:
                    self._close(tile.id)
                    self.message = f"{tile.name} closed. Its virtual machine was erased."

    def _draw(self, screen, pairs):
        screen.erase()
        height, width = screen.getmaxyx()
        columns = max(1, (width - 2) // (TILE_WIDTH + 1))
        rows_visible = max(1, (height - TOP - 3) // (TILE_HEIGHT + 1))
        first_row = max(0, self.selected // columns - rows_visible + 1)

        def put(y, x, text, style=0):
            if 0 <= y < height and x < width - 1:
                screen.addnstr(y, x, text, width - x - 1, style)

        speed = "fast (KVM)" if kvm_ready() else "slow (no KVM)"
        status = f"{available_memory_mb()} MB free   VMs: {speed}"
        put(0, 2, "BubblyVM", curses.A_BOLD)
        put(0, max(12, width - len(status) - 2), status)
        put(1, 2, "Every tile opens in its own virtual machine.")
        if not self.tiles:
            put(TOP, 2, f"No tiles found in {self.manager.paths.tiles}")

        for index, tile in enumerate(self.tiles):
            row = index // columns - first_row
            if not 0 <= row < rows_visible:
                continue
            y = TOP + row * (TILE_HEIGHT + 1)
            x = 2 + (index % columns) * (TILE_WIDTH + 1)
            style = pairs[tile.color] | curses.A_BOLD
            chosen = index == self.selected
            edge = "#" if chosen else " "
            for line in range(TILE_HEIGHT):
                full = line in (0, TILE_HEIGHT - 1)
                middle = edge * (TILE_WIDTH - 2) if full else " " * (TILE_WIDTH - 2)
                put(y + line, x, edge + middle + edge, style)
            put(y + 1, x + 2, tile.name, style)
            put(y + 2, x + 2, tile.description, style)
            running = tile.id in self.open_apps
            put(y + 4, x + 2, "* RUNNING" if running else "", style)

        put(height - 3, 2, self.message, curses.A_BOLD)
        put(height - 2, 2, HELP)
        put(height - 1, 2, HELP_IN_APP)
        screen.refresh()
        return columns

    def _power_screen(self, screen):
        screen.erase()
        lines = ["Turn off BubblyVM?", "", "S: shut down", "R: restart"]
        lines += ["Any other key: go back", ""]
        lines += ["Open apps will be closed and erased."] if self.open_apps else []
        for offset, line in enumerate(lines):
            screen.addstr(2 + offset, 4, line)
        screen.refresh()
        screen.timeout(-1)
        key = screen.getch()
        screen.timeout(1000)
        return {ord("s"): "poweroff", ord("r"): "reboot"}.get(key | 0x20)


def run_launcher(manager, power_menu=False, notice=""):
    # A short delay keeps the Escape key from feeling stuck.
    os.environ.setdefault("ESCDELAY", "25")
    return Launcher(manager, power_menu, notice).run()
