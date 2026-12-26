# Building BubblyVM

You do not have to build it yourself. GitHub builds and tests it after every change, and the
[Installation Guide](installation.md) shows where to download the result.

To build it, you need Ubuntu, Debian, or Ubuntu inside Windows (WSL), and about 3 GB of free space.

---

## 1. Install the tools

```bash
sudo apt update
sudo apt install -y git curl cpio e2fsprogs grub-common grub-efi-amd64-bin grub-pc-bin kmod \
    mtools ovmf python3-pexpect qemu-system-x86 qemu-utils shellcheck squashfs-tools xorriso
```

On Windows, install WSL first: open PowerShell as Administrator, run `wsl --install`, and restart.

## 2. Build

```bash
git clone https://github.com/Fizzolas/BubblyVM.git
cd BubblyVM
sudo build/build-all.sh
```

The result is `build/out/bubblyvm.iso`. The build downloads Alpine Linux and checks it before using it.
`sudo` is needed to set file owners inside the image. Everything is written inside this folder.

## 3. Run it in a window

```bash
build/scripts/run-image.sh
```

## 4. Test it

```bash
cd app-vm-manager
/usr/bin/python3 -m unittest discover -s tests   # checks each safety promise with real VMs
cd ..
host/tests/boot-image.py                         # starts the image and uses it, older PC style
host/tests/boot-image.py --uefi                  # the same, newer PC style
```

You can also run the tile screen straight from the source, without starting the whole system:

```bash
cd app-vm-manager
/usr/bin/python3 -m bubbly
```

---

## If the build fails

| Message | Fix |
|---|---|
| `'...' is missing` | Run step 1 again |
| `Run this with sudo` | Put `sudo` in front of the command |
| `does not match its expected checksum` | The download was damaged. Delete `build/work` and try again |
| `UEFI firmware not found` | `sudo apt install ovmf` |

Alpine's version is set in one place, `build/config.sh`.
