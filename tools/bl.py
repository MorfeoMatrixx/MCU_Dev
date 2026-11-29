#!/usr/bin/env python3
"""Send Bitlash commands to a board and print the replies (non-interactive).

Usage: bl.py [-p PORT] [-b BAUD] 'cmd1' 'cmd2' ...

Opening the port resets most Arduinos via DTR, so this waits ~2.5 s for the
bootloader to finish and the banner to print before sending the first command.
(serial-capture -s sends too early on a board that resets on open.)
"""
import argparse, serial, time

ap = argparse.ArgumentParser()
ap.add_argument('-p', '--port', default='/dev/ttyUSB0')
ap.add_argument('-b', '--baud', type=int, default=57600)
ap.add_argument('cmds', nargs='*')
a = ap.parse_args()

s = serial.Serial(a.port, a.baud, timeout=0.3)

def drain(t):
    end, out = time.time() + t, b''
    while time.time() < end:
        out += s.read(256)
    return out.decode(errors='replace')

print(drain(2.5), end='')
for c in a.cmds:
    s.write((c + '\r\n').encode())
    print(drain(1.2), end='')
