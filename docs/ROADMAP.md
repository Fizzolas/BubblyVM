# bubblyVM — Development Roadmap

> This roadmap tracks progress from pre-boot to daily-driver OS across six tiers.  
> Each tier has a concrete definition of done. No tier is "complete" until all checkboxes are verified.

---

## Current Status: Tier 0 complete in test VMs, Tier 1 partly done

The image starts, shows the tiles, and runs each app in its own VM. BubblyVM uses the **Linux kernel**, as
the architecture always described. The from-scratch kernel in `host/kernel` is paused, so the kernel items
below are met by Linux instead of by our own code.

A box is ticked only when a test has shown it working. "(CI)" means GitHub repeats that test on every change.

### Next steps, in order

1. **Keep folder.** A safe place for files you choose to save, since every app is erased on close. This comes first because without it BubblyVM cannot be used for real work. Done when: a note saved to Keep is still there after a restart, and an app that was not given Keep cannot see it.
2. **Real PC test.** Start from USB on at least one laptop and one desktop. Done when: the tiles appear, the keyboard works, and an app opens with KVM.
3. **One graphical app.** A real web browser in its own VM, filling the screen, with mouse. Done when: a normal website can be read and clicked through, and closing the browser erases its VM.
4. **Windows and tiles.** Several graphical apps side by side in the first glass-style desktop.
5. **Wi-Fi and sound.**
6. **Installer and updates.**
7. **Windows apps, then graphics card passthrough.** Last, because they are the hardest and depend most on the PC.

---

## Tier 0 — Boots to Kernel Console

**Definition of Done:** System boots in QEMU, kernel initializes, prints to serial/framebuffer console. No userland required.

### Boot Domain
- [x] Choose and configure bootloader: GRUB2, for BIOS and UEFI
- [x] Boot layout: one ISO that works from a disc or USB stick
- [x] Kernel entry for x86_64 long mode (Linux)
- [x] Serial output (COM1)
- [x] Screen output in BIOS and UEFI modes
- [x] Version shown at startup, clean shutdown (CI)
- [x] Boot confirmed in QEMU, BIOS mode (CI)
- [x] Boot confirmed in QEMU, UEFI mode via OVMF (CI)

### Kernel Baseline
- [x] Provided by Linux: long mode, GDT/IDT, interrupts, memory map, allocators, guard pages, timers, panic handling

### Validation Criteria
- [x] QEMU BIOS boot: output visible on serial and screen
- [x] QEMU UEFI boot: output visible on serial and screen
- [x] Every startup step reports ok or FAIL
- [x] Panic test: a deliberate crash shows a message, then restarts after 30 seconds (checked by hand)

---

## Tier 1 — Usable Text-Mode OS

**Definition of Done:** User can boot to a shell, run commands, read/write files, and access basic networking.

### One VM per app (BubblyVM's main feature)
- [x] Tile screen lists apps and opens them (CI)
- [x] Each app runs in its own VM (CI)
- [x] Every launch starts clean (CI)
- [x] Apps cannot see each other's files (CI)
- [x] No network unless the tile allows it (CI)
- [x] Leave an app running, open another, and come back (CI)
- [x] Leftovers from a crash are erased (CI)
- [x] A clear message when memory runs out or an app's VM crashes (CI)
- [ ] Apps keep running if the tile screen itself crashes

### Userland
- [x] Init process, shell and core utilities (BusyBox)
- [x] Terminal tile with history and Tab completion
- [ ] Settings, such as keyboard layout and time zone

### Storage
- [x] System runs from memory without touching the PC's disks
- [ ] Keep folder for saved files (next step 1)
- [ ] Persistent writes survive reboot

### Networking
- [x] Wired card detected and address obtained by DHCP (CI)
- [x] A tile with network access can open a secure website (CI)
- [ ] Tested on a real network card
- [ ] Wi-Fi

### Logging
- [x] Kernel log (`dmesg`) and startup log (`/run/bubbly-startup.log`)
- [ ] Logs kept across restarts

### Validation Criteria (Tier 1 Complete)
- [x] Boot to the tile screen in under 20 seconds in QEMU with 2 processors and 2 GB of memory (19 seconds without KVM, December 2026)
- [ ] Create a file, restart, read it back
- [ ] No crash or hang during a 1-hour idle test
- [ ] Starts on a real PC

---

## Tier 2 — Basic Desktop OS

**Definition of Done:** User can boot to a graphical environment, open a file manager and terminal, and change basic settings.

*Tier 2 planning begins after Tier 1 validation is complete.*

### Planned Areas
- [ ] Graphical compositor / display server
- [ ] Tile launcher (bubblyVM's Aero-style VM-per-app UI)
- [ ] File manager
- [ ] Terminal emulator
- [ ] Settings app skeleton (Display, Sound, Network, Accounts)
- [ ] Notification framework
- [ ] Login screen
- [ ] USB device detection and mount
- [ ] Audio output (ALSA or equivalent)
- [ ] Wi-Fi management UI

---

## Tier 3 — Daily Driver

*Planning begins after Tier 2 validation.*

- Full accessibility implementation
- App ecosystem and package manager
- Installer (guided + advanced)
- Recovery environment
- Update system with rollback
- Backup and restore
- Broad peripheral support
- Full settings system (all 20 categories)

---

## Tier 4 — Broad PC Support + Portable Architecture

*Planning begins after Tier 3 validation.*

- Hardware compatibility database populated
- Real hardware testing (beyond QEMU)
- Architecture abstraction layer formalized
- ARM64 feasibility document complete
- Installer works on diverse real hardware

---

## Tier 5 — Multi-Architecture

*Planning begins after Tier 4 validation.*

- ARM64 port in development
- RISC-V exploratory build
- Architecture-neutral subsystem interfaces verified

---

## Milestone Tracking

| Milestone | Target Tier | Status |
|-----------|-------------|--------|
| Repo scaffolding and spec docs | Pre-Tier 0 | ✅ Complete |
| Bootloader configured and tested in QEMU | Tier 0 | ✅ Complete |
| Kernel boots to console | Tier 0 | ✅ Complete (Linux kernel) |
| Shell accessible, basic utilities work | Tier 1 | ✅ Complete |
| Each app runs in its own disposable VM | Tier 1 | ✅ Complete (text apps) |
| Persistent storage read/write | Tier 1 | 🔲 Not started |
| Basic networking functional | Tier 1 | 🟡 Wired works in QEMU, untested on real PCs |
| Graphical environment boots | Tier 2 | 🔲 Not started |
| Tile launcher functional | Tier 2 | 🟡 Text version works, graphical not started |
| Full settings app | Tier 3 | 🔲 Not started |
| Installer complete | Tier 3 | 🔲 Not started |
| Recovery environment | Tier 3 | 🔲 Not started |
