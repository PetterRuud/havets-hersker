"""Stands in for RecompLauncher at the other end of the line for achievements (src/launcher_line.gd): starts a program with the line's name in
RL_SESSION, answers its hello, and shows all it says. A socket on macOS and Linux, a pipe on Windows with two places open, as the launcher
keeps one to spare (with --one there is one, and Godot does not get in).

    python3 tools/fake_launcher.py $GODOT --headless --path . -s tests/achievements.gd -- launcher     # two deeds, and their check
    python3 tools/fake_launcher.py $GODOT --path .                                                    # the game, played
"""
import json
import os
import subprocess
import sys
import tempfile
import threading

said = []


def hear(read, write):
    """One visitor, until they go."""
    rest = b""
    while True:
        part = read()
        if not part:
            return
        *lines, rest = (rest + part).split(b"\n")
        for line in lines:
            what = json.loads(line)
            said.append(what)
            print("launcher hears:", json.dumps(what), flush=True)
            if what["t"] == "hello":
                write(b'{"t":"quiet"}\n')


def sockets():
    import socket
    at = os.path.join(tempfile.mkdtemp(), "rl.sock")
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(at)
    server.listen(2)

    def serve():
        while True:
            visitor, _ = server.accept()
            hear(lambda: visitor.recv(4096), visitor.sendall)

    threading.Thread(target=serve, daemon=True).start()
    return at


def pipes(places):
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateNamedPipeW.restype = wintypes.HANDLE
    for call in (kernel.ConnectNamedPipe, kernel.DisconnectNamedPipe, kernel.CloseHandle):
        call.argtypes = [wintypes.HANDLE] + ([ctypes.c_void_p] if call is kernel.ConnectNamedPipe else [])
    for call in (kernel.ReadFile, kernel.WriteFile):
        call.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    at = r"\\.\pipe\RecompLauncher-%d" % os.getpid()

    def serve():
        # Both ways, bytes, as many places as wanted.
        pipe = kernel.CreateNamedPipeW(at, 3, 0, 255, 65536, 65536, 0, None)
        ready.release()
        while True:
            if not kernel.ConnectNamedPipe(pipe, None) and ctypes.get_last_error() != 535:  # 535: they were there already
                kernel.DisconnectNamedPipe(pipe)
                continue
            print("launcher: somebody at the pipe", flush=True)
            took, buffer = wintypes.DWORD(), ctypes.create_string_buffer(4096)

            def read():
                return buffer.raw[:took.value] if kernel.ReadFile(pipe, buffer, 4096, ctypes.byref(took), None) else b""

            hear(read, lambda text: kernel.WriteFile(pipe, text, len(text), ctypes.byref(wintypes.DWORD()), None))
            kernel.DisconnectNamedPipe(pipe)

    ready = threading.Semaphore(0)
    for _ in range(places):
        threading.Thread(target=serve, daemon=True).start()
        ready.acquire()
    return at


if __name__ == "__main__":
    command = [part for part in sys.argv[1:] if part != "--one"]
    if not command:
        sys.exit(__doc__)
    name = pipes(1 if "--one" in sys.argv else 2) if os.name == "nt" else sockets()
    ended = subprocess.run(command, env={**os.environ, "RL_SESSION": name}).returncode
    kinds = [what["t"] for what in said]
    good = ended == 0 and kinds[:1] == ["hello"] and ("launcher" not in command or kinds.count("event") == 2)
    print("FAKE LAUNCHER", "OK" if good else f"FAIL (the program ended with {ended}, heard {kinds})")
    sys.exit(0 if good else 1)
