# bubblyVM — Error Tracker

> Maintained by: AI Project Manager  
> Updated: 2026-12-26  
> Format: One row per discovered issue. Never delete rows — mark resolved issues with ✅ in Fix Status.

---

## Active Issues

| # | Timestamp | Section | File / Function | Error Type | Symptoms | Logs / Evidence | Suspected Cause | Fix Attempted | Fix Status | Verification Test |
|---|-----------|---------|-----------------|------------|----------|-----------------|-----------------|---------------|------------|-------------------|
| 13 | 2026-12-26 | App VMs | `app-vm-manager/bubbly/vm.py` | `BOOT` | Rarely, an app's VM turns off about 3 seconds after opening, before its Linux prints anything | Seen twice in about 60 fresh starts of the image on a computer with no KVM. The second time was captured: exit code 0, both logs empty. Not seen in 60 direct launches or in CI with KVM | Unknown. It was only seen with a VM inside an emulated computer, so the emulator is one possibility | A new VM is started once, automatically. Checked by killing the first VM on purpose; the rare failure itself did not return in 25 more fresh starts. Crash reports now include the shutdown reason | 🔶 Worked around, cause not found | 100 fresh starts on a real PC with no entry in `/run/bubbly/last-crash.log` |
| 1 | 2026-12-26 | Kernel (paused): Build | `host/kernel/Makefile` | `BOOT` | `make` fails: `stdint.h` not found | `make` in `host/kernel` | `-nostdinc` hides the compiler's own headers | None. The kernel is paused | ⏸ Paused | `make` completes |
| 2 | 2026-12-26 | Kernel (paused): Build | `host/kernel/Makefile` | `BOOT` | Only 3 files are compiled, as 32-bit, so most of the kernel is never included | Read the code | File list and flags never updated for 64-bit; include paths and linker script do not match | None. The kernel is paused | ⏸ Paused | `make` completes and links every file |
| 3 | 2026-12-26 | Kernel (paused): Build | `host/kernel/arch/x86_64/idt_stubs.asm` | `BOOT` | `~0xFULL` is not valid NASM | Read the code | C number suffix used in assembly | None. The kernel is paused | ⏸ Paused | File assembles |
| 4 | 2026-12-26 | Kernel (paused): Boot | `host/kernel/arch/x86_64/boot/boot32.asm` | `BOOT` | `enter_long_mode` is never called | Read the code | Startup steps not joined up | None. The kernel is paused | ⏸ Paused | 64-bit message appears on serial |
| 5 | 2026-12-26 | Kernel (paused): Boot | `host/kernel/arch/x86_64/boot/` | `BOOT` | Clearing memory runs 4x too far and wipes the saved boot information | Read the code | Byte count used with a 4-byte store | None. The kernel is paused | ⏸ Paused | Memory map prints correctly |
| 6 | 2026-12-26 | Kernel (paused): Memory | `host/kernel/arch/x86_64/pmm.c` | `KERNEL` | The page map can be placed on top of the kernel | Read the code | Uses the start of the largest memory region without checking | None. The kernel is paused | ⏸ Paused | Kernel survives allocating every page |
| 7 | 2026-12-26 | Kernel (paused): Memory | `host/kernel/mm/kmalloc.c` | `KERNEL` | Memory is lost when a block is not split | Read the code | Leftover size is not recorded | None. The kernel is paused | ⏸ Paused | Repeated allocate and free returns to the starting size |
| 8 | 2026-12-26 | Kernel (paused): Memory | `host/kernel/arch/x86_64/boot/` | `KERNEL` | A null pointer does not crash cleanly | Read the code | Page 0 is mapped | None. The kernel is paused | ⏸ Paused | Deliberate null read shows a panic message |
| 9 | 2026-12-26 | Kernel (paused): Tasks | `host/kernel/arch/x86_64/sched.asm`, `sched.c` | `KERNEL` | Task switching damages the stack; new tasks run with interrupts off; `sched_tick` is never called | Read the code | Never run | None. The kernel is paused | ⏸ Paused | Two tasks print in turn |
| 10 | 2026-12-26 | Kernel (paused): Interrupts | `host/kernel/arch/x86_64/idt_stubs.asm` | `KERNEL` | Returning from an interrupt restores the wrong stack | Read the code | `rdi` is overwritten by the handler | None. The kernel is paused | ⏸ Paused | 1000 timer ticks without a crash |

---

## Resolved Issues

| # | Date | Section | Symptoms | Cause | Fix Status | Verified by |
|---|------|---------|----------|-------|------------|-------------|
| 11 | 2026-12-26 | App VMs | Apps with network access got no address | The `af_packet` driver was missing from the VM starter | ✅ Fixed | `test_network_only_when_the_tile_allows_it` |
| 12 | 2026-12-26 | Host | Startup messages were missing from the serial port | They were only sent to the main display | ✅ Fixed | `host/tests/boot-image.py` |

---

## Usage Rules

- **Log immediately** when a validation check fails — do not wait until the end of a session.
- **Do not proceed** to the next validation check until root cause is hypothesized and a fix is planned.
- **After applying fix:** Re-run only the failed check, then 2× more for intermittency, then continue.
- **Weekly review:** Look for patterns across failures (e.g., 3 USB storage failures → driver issue).
- **Archive:** Move entries older than 2 weeks with verified fixes to the Resolved section.

---

## Error Type Reference

| Code | Meaning |
|------|---------|
| `BOOT` | Bootloader or early kernel failure |
| `KERNEL` | Kernel panic, memory fault, scheduler issue |
| `DRIVER` | Device driver failure or misdetection |
| `FS` | Filesystem corruption, mount failure, I/O error |
| `NET` | Network connectivity, DHCP, DNS, Wi-Fi failure |
| `UI` | UI rendering, focus, input handling failure |
| `SETTINGS` | Settings backend or UI failure |
| `SECURITY` | Auth, permissions, or privilege failure |
| `RECOVERY` | Recovery environment or safe mode failure |
| `PERF` | Performance below target threshold |
| `A11Y` | Accessibility feature failure |
| `DOCS` | Documentation inaccuracy or gap |
| `COMPAT` | Hardware compatibility regression |
| `PKG` | Package manager or update failure |
