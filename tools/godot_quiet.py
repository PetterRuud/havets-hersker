#!/usr/bin/env python3
"""Runs Godot on macOS so that it draws, but opens no window and never takes the keyboard from what you are doing.

    python3 tools/godot_quiet.py [-t SECONDS] GODOT'S ARGUMENTS
    python3 tools/godot_quiet.py -t 100 --path . --resolution 1280x960 -s .shots/check_book_ny.gd

For the scripts that take screenshots: headless Godot draws nothing, and a Godot window comes to the front whatever it is
told. This is the way the editor runs a game in its Game tab: the game draws off screen for a window that is the
editor's. The editor's place is taken by a port on this machine that listens and answers nothing. Nothing can cover the
picture, so --always-on-top is not needed. After SECONDS (300) it is stopped, with exit code 124.

GODOT, in the environment, is another program than /Applications/Godot.app's.
"""
import os
import socket
import subprocess
import sys
import threading

GODOT = os.environ.get("GODOT", "/Applications/Godot.app/Contents/MacOS/Godot")


def drain(connection):
    try:
        while connection.recv(65536):
            pass
    except OSError:
        pass


def listen(server):
    while True:
        try:
            connection, _ = server.accept()
        except OSError:
            return
        threading.Thread(target=drain, args=(connection,), daemon=True).start()


def main():
    args, most = sys.argv[1:], 300.0
    if args[:1] == ["-t"]:
        most, args = float(args[1]), args[2:]
    if not args:
        sys.exit(__doc__)
    server = socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=listen, args=(server,), daemon=True).start()
    # A script's error is only written out: nobody is there to let the game go on after a break.
    editor = ["--embedded", "--remote-debug", "tcp://127.0.0.1:%d" % server.getsockname()[1], "--ignore-error-breaks", "--wid", "1", "--editor-pid", str(os.getpid())]
    try:
        sys.exit(subprocess.run([GODOT] + editor + args, timeout=most).returncode)
    except subprocess.TimeoutExpired:
        print("godot_quiet: stopped after %g seconds" % most, file=sys.stderr)
        sys.exit(124)


if __name__ == "__main__":
    main()
