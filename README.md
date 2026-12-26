# BubblyVM

[![Build and test](https://github.com/Fizzolas/BubblyVM/actions/workflows/build.yml/badge.svg)](https://github.com/Fizzolas/BubblyVM/actions/workflows/build.yml)

> An operating system where every app opens in its own throwaway virtual machine.

Pick a tile and a fresh virtual machine (VM) starts just for that app. Close the app and the VM is
erased, along with anything bad the app picked up.

![The BubblyVM tile screen](docs/images/tile-screen.png)

---

## What works today

This is an early **text-mode** version. It starts from a USB stick or in a test VM, and runs entirely
from memory, so it does not install anything or change your disks.

| Feature | Status |
|---|---|
| Starts on older (BIOS) and newer (UEFI) PCs | Works in a test VM. Not yet tried on a real PC |
| Tile screen with six apps: Calculator, Files, NetHack, Notes, Terminal, Web | Works |
| Each app in its own VM, erased when closed | Works |
| Several apps open at once, with switching | Works |
| No internet unless an app's tile allows it (only Web and Terminal do) | Works |
| Wired network | Works in a test VM |
| Saving files after an app closes | **Not yet. Everything is erased** |
| Wi-Fi, sound, mouse, graphical apps, Windows apps | Not yet |
| Glass-style desktop, Security Node, installer, GPU passthrough | Not yet |

See [Known Limitations](docs/KNOWN_LIMITATIONS.md) for the full list and the
[Roadmap](docs/ROADMAP.md) for what comes next.

---

## Try it

1. Open the [latest successful build](https://github.com/Fizzolas/BubblyVM/actions/workflows/build.yml?query=branch%3Amain+is%3Asuccess), click the top entry, and download **bubblyvm-image** near the bottom. GitHub asks you to sign in first.
2. Unzip it to get `bubblyvm.iso`.
3. Follow the [Installation Guide](docs/installation.md) to start it in VirtualBox or from a USB stick.

| Key | What it does |
|---|---|
| Arrow keys, Enter | Pick and open a tile |
| Ctrl + ] | Close the app you are in and erase its VM |
| Ctrl + \ | Go back to the tiles and leave the app running |
| X | Close the selected app from the tile screen |
| Q | Shut down or restart |

To build it yourself, see [Build Setup](docs/BUILD_SETUP.md).

---

## How it works

| Layer | What it does today |
|---|---|
| **Bootloader** | GRUB loads one kernel file and one system file into memory |
| **Host** | Alpine Linux with KVM/QEMU. Read-only, with changes kept in memory |
| **App VM Manager** | Starts, tracks and erases one QEMU process per app |
| **Tile Launcher** | The text tile screen |
| **App image** | One shared, read-only disk. Each VM writes to its own temporary layer |

The planned graphical design is in [architecture.md](docs/architecture.md).

---

## Repository layout

```
BubblyVM/
├── app-vm-manager/     The program that runs app VMs and draws the tile screen, plus its tests
├── tile-launcher/      Tile definitions (one small JSON file per app)
├── guest-tools/        What runs inside each app VM
├── storage/            Builds the shared app disk
├── host/               Builds the bootable system, plus its start-to-shutdown test
├── build/              Shared build scripts. Results go to build/out/
├── docs/               Documentation
├── resource-scaler/    Planned, empty
└── security-node/      Planned, empty
```

---

## License

See [LICENSE](LICENSE) for details.
