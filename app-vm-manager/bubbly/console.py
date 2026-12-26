"""Connect the user's screen and keyboard to one app VM."""

import os
import select
import socket
import sys
import termios
import threading
import time
import tty

CLOSE_KEY = b"\x1d"  # Ctrl+]
TILES_KEY = b"\x1c"  # Ctrl+\
HISTORY_BYTES = 128 * 1024

# Leave full-screen mode, reset colors, show the cursor, clear the screen.
RESET_SCREEN = b"\x1b[?1049l\x1b[?1l\x1b[0m\x1b[?25h\x1b[2J\x1b[H"


class Console:
    """Keeps reading an app's screen, even while the user looks elsewhere.

    Recent output is remembered so the app's screen can be redrawn when the
    user switches back to it.
    """

    def __init__(self, vm):
        self.vm = vm
        self._history = bytearray()
        self._output = None
        self._lock = threading.Lock()
        self.ended = threading.Event()
        self._socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._connect(str(vm.screen))
        threading.Thread(target=self._read_screen, daemon=True).start()

    def _connect(self, path):
        # The socket file appears a moment before QEMU starts listening on it.
        for _ in range(100):
            try:
                self._socket.connect(path)
                return
            except ConnectionRefusedError:
                time.sleep(0.02)
        self._socket.connect(path)

    def _read_screen(self):
        while True:
            try:
                data = self._socket.recv(65536)
            except OSError:
                data = b""
            if not data:
                break
            with self._lock:
                self._history += data
                del self._history[:-HISTORY_BYTES]
                if self._output is not None:
                    _write_all(self._output, data)
        self.ended.set()

    def attach(self, stdin=None, stdout=None):
        """Show the app until it ends. Returns 'ended', 'close' or 'tiles'."""
        stdin = sys.stdin.fileno() if stdin is None else stdin
        stdout = sys.stdout.fileno() if stdout is None else stdout
        saved = termios.tcgetattr(stdin) if os.isatty(stdin) else None
        if saved:
            tty.setraw(stdin)
        try:
            with self._lock:
                _write_all(stdout, RESET_SCREEN)
                if self._history:
                    _write_all(stdout, bytes(self._history))
                else:
                    name = self.vm.tile.name
                    text = f"Starting {name} in its own virtual machine...\r\n"
                    _write_all(stdout, text.encode())
                self._output = stdout
            return self._forward_keys(stdin)
        finally:
            with self._lock:
                self._output = None
            if saved:
                termios.tcsetattr(stdin, termios.TCSADRAIN, saved)
            _write_all(stdout, RESET_SCREEN)

    def _forward_keys(self, stdin):
        watching = [stdin]
        while not self.ended.is_set():
            ready, _, _ = select.select(watching, [], [], 0.1)
            if not ready:
                continue
            keys = os.read(stdin, 1024)
            if not keys:  # Input was a file or pipe and has run out.
                watching = []
                continue
            if CLOSE_KEY in keys:
                return "close"
            if TILES_KEY in keys:
                return "tiles"
            try:
                self._socket.sendall(keys)
            except OSError:
                break
        return "ended"

    def disconnect(self):
        try:
            self._socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self._socket.close()


def _write_all(descriptor, data):
    view = memoryview(data)
    while view:
        view = view[os.write(descriptor, view) :]
