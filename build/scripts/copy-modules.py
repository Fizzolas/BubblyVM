#!/usr/bin/env python3
"""Copy selected kernel modules, plus everything they depend on.

usage: copy-modules.py KERNEL_TREE TARGET_TREE MODULE_OR_FOLDER...

A name without a slash is one module ("virtio_blk"). A name with a slash is a
folder inside the kernel's module tree ("drivers/usb/host").
"""

import shutil
import subprocess
import sys
from pathlib import Path


def module_name(path):
    return Path(path).name.split(".ko")[0].replace("-", "_")


def main():
    source, target, *wanted = sys.argv[1:]
    (release,) = (Path(source) / "lib/modules").iterdir()
    subprocess.run(["depmod", "-b", source, release.name], check=True)

    needs = {}
    for line in (release / "modules.dep").read_text().splitlines():
        path, _, dependencies = line.partition(":")
        needs[path] = dependencies.split()
    builtin = {
        module_name(line)
        for line in (release / "modules.builtin").read_text().splitlines()
    }

    chosen = set()
    for item in wanted:
        if "/" in item:
            matches = [path for path in needs if path.startswith(f"kernel/{item}/")]
        else:
            matches = [path for path in needs if module_name(path) == item]
            if not matches and item in builtin:
                continue
        if not matches:
            sys.exit(f"copy-modules: nothing matches '{item}' in {release.name}")
        for path in matches:
            chosen.update([path, *needs[path]])

    copy_to = Path(target) / "lib/modules" / release.name
    for path in chosen:
        (copy_to / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(release / path, copy_to / path)
    for name in ("modules.order", "modules.builtin", "modules.builtin.modinfo"):
        shutil.copyfile(release / name, copy_to / name)
    subprocess.run(["depmod", "-b", target, release.name], check=True)


main()
