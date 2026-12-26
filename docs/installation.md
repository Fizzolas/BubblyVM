# Trying BubblyVM

BubblyVM runs from memory. There is no installer yet, and it does not write to your computer's disks.
You can try it in a test VM first (easiest) or start a real PC from a USB stick.

> **How far this is tested:** every build is started automatically in QEMU as both an older (BIOS) and a
> newer (UEFI) PC. It has **not** been tried in VirtualBox or on a real PC yet. If you try either one,
> please [open an issue](https://github.com/Fizzolas/BubblyVM/issues) and say what happened.

---

## Get the image

1. Sign in to GitHub and open the [successful builds](https://github.com/Fizzolas/BubblyVM/actions/workflows/build.yml?query=branch%3Amain+is%3Asuccess).
2. Click the top entry, scroll to **Artifacts**, and download **bubblyvm-image**.
3. Unzip it. The file you need is `bubblyvm.iso`.

---

## Option A: a test VM in VirtualBox

1. Install [VirtualBox](https://www.virtualbox.org/) and click **New**.
2. Choose `bubblyvm.iso` as the ISO image. Set the type to **Linux** and the version to **Other Linux (64-bit)**.
3. Give it at least **2048 MB** of memory and **2** processors. Choose not to add a hard disk.
4. If you can, open **Settings > System > Processor** and tick **Enable Nested VT-x/AMD-V**. If it is greyed out, carry on. Apps will just open more slowly.
5. Click **Start**.

---

## Option B: a real PC from a USB stick

**Making the stick erases everything on it.** Use an empty one, 1 GB or larger.

1. On Windows, open [Rufus](https://rufus.ie), choose the USB stick and `bubblyvm.iso`, and click **Start**. If it asks, pick **DD Image mode**.
2. Restart the PC and open its boot menu (often F12, F10, F2 or Esc).
3. Pick the USB stick.

If it does not start, open the PC's firmware (BIOS/UEFI) settings and check that:

- **Secure Boot** is off. BubblyVM is not signed yet.
- **Virtualization** (Intel VT-x, or AMD-V/SVM) is on. Without it, apps open slowly.

Use a network cable if you want the Web tile to work. Wi-Fi is not supported yet. To leave, press **Q**,
then **S**, and remove the stick.

---

## Using it

| Key | What it does |
|---|---|
| Arrow keys, Enter | Pick and open a tile |
| Ctrl + ] | Close the app you are in and erase its VM |
| Ctrl + \ | Go back to the tiles and leave the app running |
| X | Close the selected app from the tile screen |
| Q | Shut down or restart |

**Nothing you make inside an app is kept after you close it.** That includes text written in Notes.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| `VMs: slow (no KVM)` at the top | Turn on virtualization, as described above. Apps still work |
| `Wired network: no wired network found` | Plug in a network cable and restart |
| `Not enough free memory` | Close another app |
| "BubblyVM could not start" | Download the image again and remake the USB stick |
| "stopped unexpectedly" | BubblyVM may already have tried twice. Open the app again. If it keeps happening, please report it with the details from `/run/bubbly/last-crash.log` |
| You need the logs | Press Ctrl+Alt+F2, then Enter, for a command line. Startup results are in `/run/bubbly-startup.log`. Ctrl+Alt+F1 goes back |

---

## Adding a tile

Each tile is one file in `tile-launcher/tiles/`. The file name must match the `id`.

```json
{
  "id": "notes",
  "name": "Notes",
  "description": "Write and edit text",
  "base-image": "text-apps",
  "command": "nano",
  "color": "blue",
  "memory-mb": 160,
  "vcpus": 1,
  "network": "none"
}
```

- `command` is what runs inside the VM. The program must be in the app image, so add its Alpine package to the list in `storage/tools/build-text-apps.sh`.
- `network` is `none` (no network card at all) or `nat` (internet access).
- `color` is `blue`, `green`, `cyan`, `red`, `magenta` or `yellow`.

Rebuild the image to see the new tile.
