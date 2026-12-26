# bubblyVM — Known Limitations

> This file tracks confirmed limitations that are not yet fixed. Every entry must include a workaround (if any) and a planned fix version.

---

## Active Limitations

| # | Issue Description | Affected Hardware / Config | Workaround | Planned Fix Version | Verification Test When Fixed |
|---|-------------------|---------------------------|------------|---------------------|------------------------------|
| 1 | Nothing is saved. Closing an app erases everything in it | All | None — blocking for real work | Tier 1, Keep folder | A saved note survives a restart |
| 2 | Not yet tried on a real PC, VirtualBox or VMware | All | Use QEMU | Tier 1 | Tiles appear and an app opens on a real PC |
| 3 | Text apps only, one on screen at a time. No mouse | All | Ctrl+\ switches between open apps | Tier 2 | A graphical browser opens in its own VM |
| 4 | No Windows apps | All | None | Tier 3 | A Windows app opens from a tile |
| 5 | No Wi-Fi or sound | Mostly laptops | Network cable | Tier 2 | Joins a Wi-Fi network from the tile screen |
| 6 | Apps open slowly without KVM | VMs without nested virtualization, PCs with VT-x or AMD-V turned off | Turn on virtualization in the firmware settings | Not a bug | Top line says "fast (KVM)" |
| 7 | An app with network access can reach other devices on the home network | Web and Terminal tiles | Use tiles with no network for anything risky | Tier 2 | A Web VM cannot open the router's page |
| 8 | An app can draw a fake tile screen | All | Press Ctrl+] to be sure | Tier 2 | Trusted border the app cannot draw over |
| 9 | Secure Boot must be off | PCs with Secure Boot | Turn it off in the firmware settings | Tier 3 | Starts with Secure Boot on |
| 10 | No installer, and updates mean downloading a new image | All | Remake the USB stick | Tier 3 | Guided installer completes |
| 11 | If the tile screen crashes, open apps are lost | All | None | Tier 1 | Apps reappear after the tile screen restarts |
| 12 | Anyone at the keyboard has full control. There is no login | All | None | Tier 2 | Login screen appears |

---

## Resolved Limitations

| Issue | How it was checked |
|---|---|
| No bootable system | `host/tests/boot-image.py` in BIOS and UEFI modes |
| No initramfs or userland | Same test: opens a tile, uses the app, shuts down |

---

## Rules

- Every known limitation must have at minimum a description and affected scope.
- If there is no workaround, write "None — blocking".
- If there is no planned fix timeline, write "TBD".
- Limitations must not be removed until the verification test passes.
