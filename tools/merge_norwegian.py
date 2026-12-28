#!/usr/bin/env python3
"""Link the Norwegian game into one folder the converters can read: oldgame-no/MERGED.

The 1.3 disc (oldgame-no/CD/HDMEERE) holds the shared files, and its NOR folder the Norwegian ones
that replace them, as SETUP.INI's Language = NO has the game do. Run it after unpacking TARGET.ISO.
"""

import os
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
DISC = ROOT / "oldgame-no" / "CD" / "HDMEERE"
OUT = ROOT / "oldgame-no" / "MERGED"


def link(source: pathlib.Path) -> int:
    count = 0
    for folder, _, names in os.walk(source):
        here = pathlib.Path(folder)
        if here == DISC / "NOR" or DISC / "NOR" in here.parents and source == DISC:
            continue
        for name in names:
            target = OUT / (here / name).relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_symlink():
                target.unlink()
            target.symlink_to(here / name)
            count += 1
    return count


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    print(link(DISC), "files from the disc,", link(DISC / "NOR"), "from NOR")


if __name__ == "__main__":
    main()
