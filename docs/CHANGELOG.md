# bubblyVM — Changelog

All notable changes to the bubblyVM project are documented here.

---

## [0.1.0] — First bootable version (December 2026)

### Added
- A bootable image that starts on BIOS and UEFI, runs from memory, and opens to a tile screen
- App VM Manager: one QEMU virtual machine per app, erased on close
- If an app's virtual machine dies before the app starts, a new one is tried once and the reason is logged
- Six tiles: Calculator, Files, NetHack, Notes, Terminal, Web
- Tests that check each safety promise with real virtual machines
- A test that starts the finished image, uses it, and shuts it down
- GitHub Actions: every change is built and tested, and the image can be downloaded

### Changed
- The Linux kernel is now the base in practice, matching the README and architecture document
- The from-scratch kernel in `host/kernel` is paused. Its known problems are in `ERROR_TRACKER.md`
- Documentation separates what works today from what is planned. The unmeasured performance table was removed
- Tile files use the hyphenated names CONTRIBUTING.md asks for

### Removed
- `build/.github`, because GitHub only reads workflows from `.github` at the top of the repo

---

## [Pre-Tier 0] — March 2026

### Added
- `docs/MASTER_SPECFILE.md` — Full OS specification reference document
- `docs/ROADMAP.md` — Tier 0 through Tier 5 development roadmap with checkboxes
- `docs/ERROR_TRACKER.md` — Validation error tracking table
- `docs/KNOWN_LIMITATIONS.md` — Known limitation registry with workarounds
- `docs/CHANGELOG.md` — This file

### Notes
- At this point no bootable kernel existed.
- All repository directories are scaffolded; subsystem implementation begins with Tier 0 boot work.
