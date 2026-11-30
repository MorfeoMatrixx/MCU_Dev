#!/usr/bin/env python3
"""pirate-i2c-probe: scan an I2C bus through a Bus Pirate v3 and identify what answers,
using the plain-text knowledge base mcu-i2c-devices.txt (offline, no network).

  pirate-i2c-probe                       scan, then identify every address that answers
  pirate-i2c-probe lookup 0x40 BME280    look up addresses / names in the KB (no hardware)
  pirate-i2c-probe list                  print the whole KB
  pirate-i2c-probe read 0x40 FE 2        raw register read: write REG, repeated start, read LEN bytes

Probes only write a register pointer and read back. Addresses that may hold an output device
(I/O expanders, DACs, muxes, displays; risk=nowrite in the KB) get no register probe unless
--allow-risky is given.
"""
import argparse
import re
import sys
import time
from pathlib import Path

KB_NAME = "mcu-i2c-devices.txt"
VER_TEXT = {"hw": "tested on hardware", "web": "ID confirmed from web sources",
            "mem": "ID from datasheet knowledge, not re-verified", "-": ""}


class Dev:
    def __init__(self, addrs, name, kind, reg, length, expect, risk, ver, note):
        self.addrs, self.name, self.kind = addrs, name, kind
        self.reg, self.length, self.expect = reg, length, expect  # expect None = no probe
        self.risk, self.ver, self.note = risk, ver, note

    def probe_text(self):
        if self.expect is None:
            return "-"
        reg = "0x" + self.reg.hex().upper() if self.reg else "(read only)"
        return f"{reg} x{self.length} = {','.join(self.expect)}"


def parse_addrs(spec):
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-")
            out += range(int(lo, 16), int(hi, 16) + 1)
        else:
            out.append(int(part, 16))
    return out


def load_kb():
    here = Path(__file__).absolute()
    path = next((d / KB_NAME for d in (here.parent, here.resolve().parent) if (d / KB_NAME).exists()), None)
    if path is None:
        sys.exit(f"cannot find {KB_NAME} next to the script")
    kb = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        f = [x.strip() for x in line.split("|")]
        if len(f) != 7:
            sys.exit(f"{path}:{n}: expected 7 fields, got {len(f)}")
        addrs, name, kind, probe, risk, ver, note = f
        if risk not in ("ok", "nowrite"):
            sys.exit(f"{path}:{n}: risk must be ok or nowrite")
        reg, length, expect = b"", 0, None
        if probe != "-":
            r, ln, ex = probe.split("/")
            reg = b"" if r == "-" else bytes.fromhex(r)
            length = int(ln)
            expect = [e.upper() for e in ex.split(",")]
            if any(len(e) != 2 * length for e in expect):
                sys.exit(f"{path}:{n}: expect pattern length does not match LEN")
        kb.append(Dev(parse_addrs(addrs), name, kind, reg, length, expect, risk, ver, note))
    return kb


def match(pattern, data):
    return all(p == "." or p == h for p, h in zip(pattern, data.hex().upper()))


class BusPirate:
    """Bus Pirate v3 text terminal, 115200 8N1. Output formats as seen on firmware v6.1."""

    def __init__(self, port):
        import serial
        self.s = serial.Serial(port, 115200, timeout=0.1)
        self.ready = False

    def _read(self, timeout):
        end, buf, last = time.time() + timeout, b"", time.time()
        while time.time() < end:
            chunk = self.s.read(256)
            if chunk:
                buf, last = buf + chunk, time.time()
            elif buf.rstrip().endswith(b">") and time.time() - last > 0.05:
                break
        return buf.decode(errors="replace")

    def cmd(self, c, timeout=2.0):
        self.s.reset_input_buffer()
        self.s.write((c + "\n").encode())
        return self._read(timeout)

    def check(self):
        self.s.write(b"\n")
        if not self._read(2.0).rstrip().endswith(">"):
            sys.exit("no Bus Pirate prompt on this port (wrong port, or the device is busy)")
        if "Bus Pirate" not in self.cmd("i"):
            sys.exit("this port answers, but it is not a Bus Pirate")
        self.ready = True

    def setup_i2c(self, khz, power, pullups):
        speed = {5: "1", 50: "2", 100: "3", 400: "4"}[khz]
        self.cmd("m"); self.cmd("4"); self.cmd(speed)
        if power:
            self.cmd("W"); time.sleep(1.0)  # let the sensor power up
        if pullups:
            self.cmd("P")

    def scan(self):
        out = self.cmd("(1)", 20.0)
        return sorted({int(m, 16) for m in re.findall(r"\(0x([0-9A-Fa-f]{2}) W\)", out)})

    def read(self, addr, reg, n):
        w, r = addr << 1, (addr << 1) | 1
        head = f"[0x{w:02X}" + "".join(f" 0x{b:02X}" for b in reg) + " " if reg else "["
        out = self.cmd(f"{head}[0x{r:02X} r:{n}]" if reg else f"[0x{r:02X} r:{n}]", 3.0)
        if re.search(r"WRITE: 0x[0-9A-Fa-f]{2} NACK", out):
            return None
        m = re.search(r"READ:(.*?)(?:I2C STOP|$)", out, re.S)
        data = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(1))] if m else []
        return bytes(data) if len(data) == n else None

    def close(self):
        if self.ready:
            self.cmd("w"); self.cmd("#", 3.0)  # power off, reset to HiZ
        self.s.close()


def evaluate(addr, kb, read_fn, allow_risky):
    cands = [d for d in kb if addr in d.addrs]
    risky = any(d.risk == "nowrite" for d in cands)
    cache, rows = {}, []
    for d in cands:
        if d.expect is None:
            rows.append(("addr", d, "no ID register in the KB (address match only)"))
            continue
        key = (d.reg, d.length)
        if key not in cache:
            cache[key] = "SKIP" if (d.reg and risky and not allow_risky) else read_fn(addr, d.reg, d.length)
        got, regtxt = cache[key], ("0x" + d.reg.hex().upper() if d.reg else "read")
        if isinstance(got, str):
            rows.append(("skip", d, "ID read skipped: an output device may share this address (--allow-risky)"))
        elif got is None:
            rows.append(("no", d, f"{regtxt}: no answer"))
        elif any(match(p, got) for p in d.expect):
            rows.append(("yes", d, f"{regtxt} = {got.hex().upper()}"))
        else:
            rows.append(("no", d, f"{regtxt} = {got.hex().upper()}, want {','.join(d.expect)}"))
    return cands, rows


def show(addr, cands, rows, verbose):
    print(f"0x{addr:02X}")
    if not cands:
        print("  ? not in the KB: try `pirate-i2c-probe read 0x%02X 00 16` and the datasheet" % addr)
    labels = {"yes": "CONFIRMED", "addr": "possible ", "skip": "possible ", "no": "ruled out"}
    for status in ("yes", "addr", "skip", "no"):
        for st, d, detail in rows:
            if st == status and (st != "no" or verbose):
                ver = f" [{VER_TEXT[d.ver]}]" if st == "yes" and d.ver != "-" else ""
                print(f"  {labels[st]}  {d.name} ({d.kind}): {detail}{ver}")
    if cands and not any(st in ("yes", "addr", "skip") for st, _, _ in rows):
        print(f"  ? all {len(cands)} candidates ruled out: unknown chip or clone (add -v to see the reads)")
    elif not any(st == "yes" for st, _, _ in rows) and any(st == "addr" for st, _, _ in rows):
        print("  (no ID register to read for these: check the markings or the datasheet)")


def fmt_addrs(addrs):
    out, i = [], 0
    while i < len(addrs):
        j = i
        while j + 1 < len(addrs) and addrs[j + 1] == addrs[j] + 1:
            j += 1
        out.append(f"0x{addrs[i]:02X}" if i == j else f"0x{addrs[i]:02X}-0x{addrs[j]:02X}")
        i = j + 1
    return ",".join(out)


def cmd_scan(args, kb):
    bp = BusPirate(args.port)
    try:
        bp.check()
        bp.setup_i2c(args.speed, not args.no_power, not args.no_pullups)
        found = bp.scan()
        print(f"{len(found)} device(s) answered: " + (" ".join(f"0x{a:02X}" for a in found) or "none"))
        if not found:
            print("check wiring: SDA=MOSI, SCL=CLK, GND, sensor VCC, and Vpu wired to 3V3 if the board has no pull-ups")
        for a in found:
            cands, rows = evaluate(a, kb, bp.read, args.allow_risky)
            show(a, cands, rows, args.verbose)
    finally:
        bp.close()


def cmd_lookup(args, kb):
    for q in args.query:
        try:
            hits = [d for d in kb if int(q, 16) in d.addrs] if re.fullmatch(r"(0x)?[0-9A-Fa-f]{1,2}", q) \
                else [d for d in kb if q.lower() in (d.name + " " + d.kind).lower()]
        except ValueError:
            hits = []
        print(f"== {q}: {len(hits)} entr{'y' if len(hits) == 1 else 'ies'}")
        for d in hits:
            print(f"  {d.name} [{d.kind}] addr {fmt_addrs(d.addrs)}  probe {d.probe_text()}"
                  f"  risk {d.risk}  {VER_TEXT[d.ver] or 'no probe'}")
            if d.note:
                print(f"      {d.note}")


def cmd_list(args, kb):
    for d in kb:
        print(f"{fmt_addrs(d.addrs):<14} {d.name:<42} {d.kind:<24} {d.probe_text():<30} {d.risk}")


def cmd_read(args, kb):
    addr = int(args.addr, 16)
    reg = b"" if args.reg == "-" else bytes.fromhex(args.reg)
    bp = BusPirate(args.port)
    try:
        bp.check()
        bp.setup_i2c(args.speed, not args.no_power, not args.no_pullups)
        data = bp.read(addr, reg, args.length)
        print("no answer (NACK or short read)" if data is None else data.hex(" ").upper())
    finally:
        bp.close()


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--port", default="/dev/ttyUSB0", help="Bus Pirate serial port (default %(default)s)")
    common.add_argument("--speed", type=int, choices=(5, 50, 100, 400), default=100, help="I2C kHz (default 100)")
    common.add_argument("--no-power", action="store_true", help="do not switch the Bus Pirate supplies on (target self-powered)")
    common.add_argument("--no-pullups", action="store_true", help="leave the Bus Pirate pull-ups off")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    sc = sub.add_parser("scan", parents=[common], help="scan and identify (default)")
    sc.add_argument("--allow-risky", action="store_true", help="also write register pointers at addresses that may hold output devices")
    sc.add_argument("-v", "--verbose", action="store_true", help="also show ruled-out candidates")
    lk = sub.add_parser("lookup", help="look up addresses (0x40) or names (BME) in the KB")
    lk.add_argument("query", nargs="+")
    sub.add_parser("list", help="print the whole KB")
    rd = sub.add_parser("read", parents=[common], help="raw register read")
    rd.add_argument("addr", help="7-bit address, hex")
    rd.add_argument("reg", help="register bytes in hex (D0, 010F) or - for none")
    rd.add_argument("length", type=int)
    argv = sys.argv[1:]
    if not argv or argv[0] not in ("scan", "lookup", "list", "read", "-h", "--help"):
        argv = ["scan"] + argv  # scan is the default command
    args = ap.parse_args(argv)
    {"scan": cmd_scan, "lookup": cmd_lookup, "list": cmd_list, "read": cmd_read}[args.cmd](args, load_kb())


if __name__ == "__main__":
    main()
