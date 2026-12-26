# From-scratch kernel (paused)

This folder holds an early experiment in writing a kernel from nothing. **BubblyVM does not use it.**
The system you can boot today runs on the Linux kernel, as described in
[architecture.md](../../docs/architecture.md).

Why it is paused: BubblyVM's main feature is running each app in its own virtual machine. That needs
KVM, which is part of Linux. A new kernel would need its own hypervisor, disk, USB, network and
graphics drivers before it could open a single app.

The code does not build. The problems found are listed in
[ERROR_TRACKER.md](../../docs/ERROR_TRACKER.md) so that anyone who picks this up has a starting point.
