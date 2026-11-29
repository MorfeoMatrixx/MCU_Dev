#!/usr/bin/env python3
"""Non-interactive serial reader: print device output for N seconds, then exit."""
import argparse, sys, time
try:
    import serial
except ImportError:
    sys.exit("pyserial missing: sudo apt install python3-serial")

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("port")
p.add_argument("-b", "--baud", type=int, default=115200)
p.add_argument("-t", "--seconds", type=float, default=5)
p.add_argument("-s", "--send", help="text to send (newline appended) after opening")
p.add_argument("--reset", action="store_true", help="pulse DTR to reset the board first")
a = p.parse_args()

try:
    ser = serial.Serial(a.port, a.baud, timeout=0.2)
except serial.SerialException as e:
    sys.exit(f"cannot open {a.port}: {e} (dialout group? port busy?)")
if a.reset:
    ser.dtr = False
    time.sleep(0.1)
    ser.dtr = True
if a.send:
    ser.write((a.send + "\n").encode())
end = time.time() + a.seconds
while time.time() < end:
    data = ser.read(4096)
    if data:
        sys.stdout.write(data.decode(errors="replace"))
        sys.stdout.flush()
