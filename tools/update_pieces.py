"""Cuts a release into pieces, so that a player who has an older version downloads only what is new in it
(src/update_pieces.gd).

  python3 tools/update_pieces.py <folder with the release's three files> [<folder with an older release's lists>]

Writes beside them HavetsHersker-v<version>-update.bin, every piece of the three systems once, and for each system
HavetsHersker-v<version>-update-<system>.json, the list of its files and of the pieces they are put together from.

A piece ends where a file inside the game's pack ends, and after 1 MiB. So a picture that has not changed is the same piece in
both versions, wherever it lies, and the three systems share the pack's. Each is pressed by itself, and its SHA-256 is its name.
The pieces that came last lie first: with the older release's lists, whoever has that version, or any before it, finds all
that is missing in one stretch.
"""
import hashlib
import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import zlib

FORMAT = 1
LONGEST = 1 << 20
ENDS = {"macOS": "-macOS-universal.zip", "Windows": "-Windows-x64.zip", "Linux": "-Linux-x64.tar.gz"}
NAME = "HavetsHersker-v"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pack_cuts(path: str, size: int) -> list[int]:
    """Where the files inside a Godot pack begin and end. The pack is the file, or lies at the end of a program."""
    if size < 112:
        return []
    with open(path, "rb") as f:
        base = 0
        if f.read(4) != b"GDPC":
            f.seek(size - 12)
            length, magic = struct.unpack("<Q4s", f.read(12))
            if magic != b"GDPC" or length > size - 12:
                return []
            base = size - 12 - length
            f.seek(base)
            if f.read(4) != b"GDPC":
                return []
        version, _major, _minor, _patch, flags, files_at = struct.unpack("<5IQ", f.read(28))
        if version >= 3:
            f.seek(base + struct.unpack("<Q", f.read(8))[0])
        else:
            f.seek(64, 1)
        if flags & 2:
            files_at += base
        cuts = [base, files_at]
        for _ in range(struct.unpack("<I", f.read(4))[0]):
            f.seek(struct.unpack("<I", f.read(4))[0], 1)
            at, length = struct.unpack("<QQ", f.read(16))
            f.seek(20, 1)
            cuts += [files_at + at, files_at + at + length]
    return [cut for cut in cuts if 0 < cut < size]


def cut(path: str):
    """The file's pieces, one after another."""
    size = os.path.getsize(path)
    cuts = sorted({0, size, *pack_cuts(path, size)})
    with open(path, "rb") as f:
        for begin, end in zip(cuts, cuts[1:]):
            for at in range(begin, end, LONGEST):
                yield f.read(min(LONGEST, end - at))


def listed(folder: str, version: str, known: dict[str, dict], keep=None) -> dict:
    """The list of an unpacked game. `known` has every piece so far; `keep` is called with each new one."""
    files, pieces, numbers = [], [], {}
    for place, folders, names in os.walk(folder):
        folders.sort()
        for name in sorted(names) + [f for f in folders if os.path.islink(os.path.join(place, f))]:
            path = os.path.join(place, name)
            if os.path.islink(path):
                sys.exit(f"{path} is a link, which src/update_pieces.gd does not make")
            whole, used = hashlib.sha256(), []
            for data in cut(path):
                whole.update(data)
                key = sha256(data)
                if key not in known:
                    known[key] = {"size": len(data)}
                    if keep:
                        keep(key, data)
                if key not in numbers:
                    numbers[key] = len(pieces)
                    pieces.append(key)
                used.append(numbers[key])
            files.append({"path": os.path.relpath(path, folder).replace(os.sep, "/"), "size": os.path.getsize(path), "sha256": whole.hexdigest(),
                          "runs": bool(os.stat(path).st_mode & stat.S_IXUSR), "pieces": used})
    return {"format": FORMAT, "version": version, "files": files, "pieces": pieces}


def write(folders: dict[str, str], version: str, into: str, older: list[dict] = []) -> None:
    """The pieces and the lists of a version's unpacked games, by system."""
    since = {}
    for one in older:
        for piece in one["pieces"]:
            since[piece[0]] = piece[4]
    known: dict[str, dict] = {}
    with tempfile.TemporaryFile(dir=into) as heap:
        def keep(key: str, data: bytes) -> None:
            small = zlib.compress(data, 9)
            if len(small) >= len(data):
                small = data
            known[key] |= {"heap": heap.tell(), "packed": len(small), "since": since.get(key, version)}
            heap.write(small)

        lists = {system: listed(folder, version, known, keep) for system, folder in folders.items()}
        at = 0
        with open(os.path.join(into, f"{NAME}{version}-update.bin"), "wb") as f:
            newest_first = sorted(known.values(), key=lambda one: [int(n) for n in one["since"].split(".")], reverse=True)
            for one in newest_first:
                heap.seek(one["heap"])
                f.write(heap.read(one["packed"]))
                one["at"] = at
                at += one["packed"]
    for system, one in lists.items():
        one["pieces"] = [[key, known[key]["size"], known[key]["at"], known[key]["packed"], known[key]["since"]] for key in one["pieces"]]
        path = os.path.join(into, f"{NAME}{version}-update-{system}.json")
        with open(path, "w") as f:
            json.dump(one, f, separators=(",", ":"))
        new = sum(piece[3] for piece in one["pieces"] if piece[4] == version)
        print(f"{system}: {len(one['files'])} files of {len(one['pieces'])} pieces, {new / 1e6:.1f} MB of them new in {version}")
    print(f"the pieces: {at / 1e6:.1f} MB")


def unpack(file: str, into: str) -> None:
    if file.endswith(".tar.gz"):
        with tarfile.open(file) as t:
            t.extractall(into, filter="tar")
        return
    with zipfile.ZipFile(file) as z:
        for entry in z.infolist():
            path = z.extract(entry, into)
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode):
                sys.exit(f"{entry.filename} is a link, which src/update_pieces.gd does not make")
            if mode & stat.S_IXUSR and not entry.is_dir():
                os.chmod(path, 0o755)


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    release = sys.argv[1]
    files = {system: next((name for name in sorted(os.listdir(release)) if name.startswith(NAME) and name.endswith(end)), "") for system, end in ENDS.items()}
    if "" in files.values():
        sys.exit(f"{release} has not all three files: {files}")
    versions = {name.removeprefix(NAME).removesuffix(ENDS[system]) for system, name in files.items()}
    if len(versions) != 1:
        sys.exit(f"The files are of different versions: {versions}")
    older = []
    if len(sys.argv) == 3 and os.path.isdir(sys.argv[2]):
        for name in sorted(os.listdir(sys.argv[2])):
            if "-update-" in name and name.endswith(".json"):
                with open(os.path.join(sys.argv[2], name)) as f:
                    older.append(json.load(f))
    print(f"{len(older)} lists of an older release")
    work = tempfile.mkdtemp(prefix="havets-hersker-pieces-")
    try:
        folders = {}
        for system, name in files.items():
            folders[system] = os.path.join(work, system)
            unpack(os.path.join(release, name), folders[system])
        write(folders, versions.pop(), release, older)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
