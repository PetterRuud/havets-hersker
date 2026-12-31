"""Lets an exported game put in an update twice on this system (src/game_update.gd): from an older version to the new
one, and from the new one to itself.

  python3 tools/update_test.py <folder with the new game> [<folder with an older one>] [--headless]

Works in copies. A small server on this computer stands in for GitHub: the first two games that ask hear of a newer
version, the third does not and goes on. In the end the files have to be the new game's, and it has to be running.
Without an older game the new one is used for it, with another CREDITS.md, so that something has to change.
The server has the new version's pieces too (update_pieces.py). The second update must download pieces and not the
whole file; the list of the version before it leaves out some, so that there is something to download.
With --headless no game opens a window.
After the one of Sea Legends. .github/workflows/release.yml runs it before a release on Windows and Linux.
"""
import hashlib
import http.server
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

import update_pieces

SYSTEM = {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}[platform.system()]
PROGRAM = {"macOS": "Havets Hersker.app/Contents/MacOS/Havets Hersker", "Windows": "Havets Hersker.exe", "Linux": "HavetsHersker.x86_64"}[SYSTEM]
FILE = "HavetsHersker-v9.9.9" + {"macOS": "-macOS-universal.zip", "Windows": "-Windows-x64.zip", "Linux": "-Linux-x64.tar.gz"}[SYSTEM]
WORK = ".havets-hersker-update"
LONGEST = 600  # seconds for all of it; a machine without a graphics card is slow


def sha256(path: str) -> str:
    total = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            total.update(part)
    return total.hexdigest()


def files(folder: str) -> dict[str, str]:
    """Every file with its SHA-256, without the folder an update is made ready in."""
    found = {}
    for place, folders, names in os.walk(folder):
        folders[:] = [f for f in folders if f != WORK]
        for name in names:
            path = os.path.join(place, name)
            found[os.path.relpath(path, folder)] = sha256(path)
    return found


def pack(folder: str, into: str) -> None:
    if SYSTEM == "macOS":
        subprocess.run(["ditto", "-c", "-k", "--norsrc", "--noextattr", "--noqtn", folder, into], check=True)
    elif SYSTEM == "Windows":
        shutil.make_archive(into.removesuffix(".zip"), "zip", folder)
    else:
        with tarfile.open(into, "w:gz", compresslevel=1) as t:
            for name in sorted(os.listdir(folder)):
                t.add(os.path.join(folder, name), name)


def running() -> bool:
    if SYSTEM == "Windows":
        return PROGRAM in subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {PROGRAM}"], capture_output=True, text=True).stdout
    return subprocess.run(["pgrep", "-f", app], capture_output=True).returncode == 0


def stop() -> None:
    if SYSTEM == "Windows":
        subprocess.run(["taskkill", "/F", "/IM", PROGRAM], capture_output=True)
    else:
        subprocess.run(["pkill", "-f", app], capture_output=True)


folders = [arg for arg in sys.argv[1:] if arg != "--headless"]
if len(folders) not in (1, 2):
    sys.exit(__doc__)
newer = os.path.abspath(folders[0])
older = os.path.abspath(folders[-1])
work = tempfile.mkdtemp(prefix="havets-hersker-update-test-")
app = os.path.join(work, "app")
shutil.copytree(older, app, symlinks=True)
if older == newer:
    with open(os.path.join(app, "CREDITS.md"), "a") as f:
        f.write("older\n")
wanted = files(newer)
packed = os.path.join(work, FILE)
pack(newer, packed)
digest, size = sha256(packed), os.path.getsize(packed)
if SYSTEM != "Windows":
    os.chmod(os.path.join(newer, PROGRAM), 0o755)
    os.chmod(os.path.join(app, PROGRAM), 0o755)
PIECES, LIST = "HavetsHersker-v9.9.9-update.bin", f"HavetsHersker-v9.9.9-update-{SYSTEM}.json"
update_pieces.write({SYSTEM: newer}, "9.9.9", work)
os.mkdir(os.path.join(work, "before"))
update_pieces.write({SYSTEM: app}, "9.9.8", os.path.join(work, "before"))
with open(os.path.join(work, "before", LIST.replace("9.9.9", "9.9.8")), "rb") as f:
    had = [f.read()]
with open(os.path.join(work, LIST)) as f:
    thinned = json.load(f)
for piece in thinned["pieces"][::400]:
    piece[0] = "0" * 64
had.append(json.dumps(thinned).encode())
asked = 0
got: list[list[str]] = [[], [], [], []]  # what each game has asked for


class GitHub(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        global asked
        if self.path == "/latest.json":
            asked += 1
            print(f"{time.time() - start:5.0f} s  game {asked} asks for the latest version", flush=True)
            assets = [{"name": name, "size": os.path.getsize(os.path.join(work, name)), "digest": "sha256:" + total, "browser_download_url": f"{address}/{name}"}
                      for name, total in {FILE: digest, PIECES: "", LIST: sha256(os.path.join(work, LIST))}.items()]
            body = json.dumps({"tag_name": "v9.9.9" if asked < 3 else "v0.0.1", "body": "A test.", "assets": assets}).encode()
            self.answer(len(body))
            self.wfile.write(body)
        elif self.path in ("/" + FILE, "/" + PIECES, "/" + LIST):
            name, span = self.path[1:], self.headers.get("Range", "")
            print(f"{time.time() - start:5.0f} s  and downloads {name} {span}", flush=True)
            got[asked].append(name)
            with open(os.path.join(work, name), "rb") as f:
                if span:
                    begin, end = (int(n) for n in span.removeprefix("bytes=").split("-"))
                    f.seek(begin)
                    self.answer(end + 1 - begin, 206)
                    self.wfile.write(f.read(end + 1 - begin))
                else:
                    self.answer(os.path.getsize(f.name))
                    shutil.copyfileobj(f, self.wfile)
        elif self.path.endswith(f"-update-{SYSTEM}.json") and 0 < asked < 3:
            self.answer(len(had[asked - 1]))
            self.wfile.write(had[asked - 1])
        else:
            self.send_error(404)

    def answer(self, length: int, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(length))
        self.end_headers()

    def log_message(self, *_args) -> None:
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
address = f"http://127.0.0.1:{server.server_port}"
threading.Thread(target=server.serve_forever, daemon=True).start()
start = time.time()
first = sorted(name for name, total in files(app).items() if wanted.get(name) != total)
print(f"{SYSTEM}: {len(first)} files of the older game are not the new one's: {', '.join(first[:6])}", flush=True)
log = open(os.path.join(work, "log"), "w")
data = os.path.join(work, "data")
os.mkdir(data)
without = ["--headless"] if "--headless" in sys.argv else []
subprocess.Popen([os.path.join(app, PROGRAM), *without, "--", f"--update-test={address}/latest.json"], stdout=log, stderr=log,
                 env={**os.environ, "RECOMPLAUNCHER_DATA": data})
while asked < 3 and time.time() - start < LONGEST:
    time.sleep(1)
# The third clears away after some seconds (Start.AFTER_UPDATE).
time.sleep(20)

problems = []
if asked < 3:
    problems.append(f"only {asked} games have started, not 3")
elif not running():
    problems.append("the new game is not running")
if PIECES not in got[2] or FILE in got[2]:
    problems.append(f"the second update has downloaded {', '.join(got[2]) or 'nothing'}")
if os.path.exists(os.path.join(app, WORK)):
    problems.append("the folder of the update is still there")
stop()
time.sleep(3)
there = files(app)
problems += [f"{name}: {'is missing' if name not in there else 'is not the new one'}" for name in wanted if there.get(name) != wanted[name]]
problems += [f"{name}: left over" for name in there if name not in wanted]
with open(os.path.join(work, "log"), errors="replace") as f:
    print(f.read().strip()[-1500:])
print("\n".join("FAILED  " + p for p in problems) or "ok      updated twice, and running")
shutil.rmtree(work, ignore_errors=True)
sys.exit(len(problems) > 0)
