#!/usr/bin/env python3
"""A bad line between two games on one machine, for the two-machine check (notes/multiplayer.md): what goes to the port LISTEN
goes on to 127.0.0.1:TO and back, and on the way some of it is lost, all of it is late, and the line can be cut.

    python3 tools/bad_line.py LISTEN TO [--loss 0.1] [--lag 150] [--jitter 40] [--cut FILE SECONDS]

--loss is the share lost in each direction, --lag and --jitter are milliseconds in each direction. --cut: the line is dead for
SECONDS from when FILE says "CUT NOW" (tools/two_machines.gd, gone=cut). It says each ten seconds what has gone through.
"""
import argparse
import heapq
import random
import selectors
import socket
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("listen", type=int)
parser.add_argument("to", type=int)
parser.add_argument("--loss", type=float, default=0.0)
parser.add_argument("--lag", type=float, default=0.0)
parser.add_argument("--jitter", type=float, default=0.0)
parser.add_argument("--cut", nargs=2, metavar=("FILE", "SECONDS"))
args = parser.parse_args()

door = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
door.bind(("127.0.0.1", args.listen))
watch = selectors.DefaultSelector()
watch.register(door, selectors.EVENT_READ, None)
# Each guest has a socket of its own towards the host, as it would have an address of its own.
guests = {}
late = []  # (when, number, socket, address, data)
number = lost = through = 0
cut_until = 0.0
cut_done = False
told = time.monotonic()

while True:
    now = time.monotonic()
    while late and late[0][0] <= now:
        _, _, out, address, data = heapq.heappop(late)
        try:
            out.sendto(data, address)
        except OSError:
            pass  # nobody is there at the moment
        through += 1
    if args.cut and not cut_done and Path(args.cut[0]).exists() and "CUT NOW" in Path(args.cut[0]).read_text():
        cut_done = True
        cut_until = now + float(args.cut[1])
        print(f"cut for {args.cut[1]} s", flush=True)
    if now - told >= 10:
        told = now
        print(f"{through} went through, {lost} were lost", flush=True)
    for key, _ in watch.select(max(0.0, min(0.05, late[0][0] - now)) if late else 0.05):
        try:
            data, address = key.fileobj.recvfrom(65536)
        except OSError:
            continue
        if key.fileobj is door:
            if address not in guests:
                guests[address] = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                guests[address].bind(("127.0.0.1", 0))
                watch.register(guests[address], selectors.EVENT_READ, address)
            out, to = guests[address], ("127.0.0.1", args.to)
        else:
            out, to = door, key.data
        now = time.monotonic()
        if now < cut_until or random.random() < args.loss:
            lost += 1
            continue
        number += 1
        heapq.heappush(late, (now + max(0.0, random.gauss(args.lag, args.jitter / 2)) / 1000, number, out, to, data))
