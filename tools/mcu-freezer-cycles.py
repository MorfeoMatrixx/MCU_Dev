#!/usr/bin/env python3
"""mcu-freezer-cycles: find defrost cycles in the Adafruit IO freezer-temp feed.

Downloads the (public) feed history, estimates the normal temperature with a rolling median,
and reports every excursion above it: start, end, duration, peak, and the interval between cycles.
No credentials are needed while the feed is public.

  mcu-freezer-cycles                  # last 48 h, defaults
  mcu-freezer-cycles --hours 24 --rise 2
  mcu-freezer-cycles --all            # include the bench/cooldown data too

By default only the time since the module was last at ambient (> 15 C) and finished cooling is analysed.
"""
import argparse
import json
import statistics
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://io.adafruit.com/api/v2/{user}/feeds/{feed}/data"


def parse_ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def fetch(user, feed, since, until):
    """All points in [since, until], newest first from the API, returned oldest first."""
    points, end = [], until
    while True:
        q = urllib.parse.urlencode({
            "start_time": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end_time": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": 1000,
        })
        req = urllib.request.Request(API.format(user=user, feed=feed) + "?" + q,
                                     headers={"User-Agent": "mcu-freezer-cycles"})
        with urllib.request.urlopen(req, timeout=30) as r:
            page = json.load(r)
        if not page:
            break
        for p in page:
            try:
                points.append((parse_ts(p["created_at"]), float(p["value"])))
            except (ValueError, KeyError):
                pass
        if len(page) < 1000:
            break
        end = parse_ts(page[-1]["created_at"]) - timedelta(seconds=1)   # next (older) page
    points = sorted(set(points))
    return points


def trim_to_freezer(points, ambient, cold, settle):
    """Drop everything up to the end of the last cooldown from ambient.

    Returns (points, info). The freezer period starts `settle` after the first reading
    at or below `cold` following the last reading above `ambient`.
    """
    last_amb = None
    for i, (_, v) in enumerate(points):
        if v > ambient:
            last_amb = i
    if last_amb is None:
        return points, "no ambient-temperature readings in the window: using all of it"
    amb_t = points[last_amb][0]
    cold_t = next((t for t, v in points[last_amb + 1:] if v <= cold), None)
    if cold_t is None:
        return [], f"last above {ambient:g} C at {local(amb_t)} and not yet down to {cold:g} C"
    start = cold_t + settle
    kept = [p for p in points if p[0] >= start]
    return kept, (f"in the freezer since ~{local(amb_t)} (last above {ambient:g} C); "
                  f"cooldown reached {cold:g} C at {local(cold_t)}, analysing from {local(start)}")


def rolling_median(points, window):
    """Median of the values within +-window/2 of each point."""
    half = window / 2
    out, lo, hi = [], 0, 0
    n = len(points)
    for i, (t, _) in enumerate(points):
        while points[lo][0] < t - half:
            lo += 1
        while hi < n and points[hi][0] <= t + half:
            hi += 1
        out.append(statistics.median(v for _, v in points[lo:hi]))
    return out


def find_cycles(points, base, rise, end_margin, merge_gap):
    """An excursion starts when temp > baseline+rise and ends when it is back under baseline+end_margin."""
    cycles, cur = [], None
    for (t, v), b in zip(points, base):
        if cur is None:
            if v > b + rise:
                cur = {"start": t, "end": t, "peak": v, "peak_t": t, "base": b, "n": 1}
        else:
            if v > cur["peak"]:
                cur["peak"], cur["peak_t"] = v, t
            if v < b + end_margin:
                cur["end"] = t
                cycles.append(cur)
                cur = None
            else:
                cur["end"] = t
                cur["n"] += 1
    if cur:
        cur["open"] = True
        cycles.append(cur)
    merged = []
    for c in cycles:                                  # merge excursions split by a brief dip
        if merged and (c["start"] - merged[-1]["end"]) <= merge_gap and not merged[-1].get("open"):
            m = merged[-1]
            m["end"] = c["end"]
            if c["peak"] > m["peak"]:
                m["peak"], m["peak_t"] = c["peak"], c["peak_t"]
            m["open"] = c.get("open", False)
        else:
            merged.append(c)
    return merged


def local(t):
    return t.astimezone().strftime("%m-%d %H:%M")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", default="morfeo_matrixx")
    ap.add_argument("--feed", default="freezer-temp")
    ap.add_argument("--hours", type=float, default=48, help="history to analyse (default 48)")
    ap.add_argument("--skip-hours", type=float, default=0, help="ignore this many hours at the start")
    ap.add_argument("--all", action="store_true",
                    help="analyse the whole window; by default only the time since the last cooldown from ambient")
    ap.add_argument("--ambient", type=float, default=15.0,
                    help="readings above this are 'outside the freezer' (default 15)")
    ap.add_argument("--cold", type=float, default=-10.0,
                    help="the cooldown is over once the reading is at or below this (default -10)")
    ap.add_argument("--settle-min", type=float, default=20,
                    help="extra minutes ignored after the cooldown (default 20)")
    ap.add_argument("--rise", type=float, default=3.0, help="degrees above normal that count as a defrost (default 3)")
    ap.add_argument("--end-margin", type=float, default=1.5, help="cycle ends when back within this of normal (default 1.5)")
    ap.add_argument("--window-hours", type=float, default=6, help="rolling-median window for 'normal' (default 6)")
    ap.add_argument("--merge-min", type=float, default=10, help="merge excursions closer than this many minutes (default 10)")
    a = ap.parse_args()

    until = datetime.now(timezone.utc)
    since = until - timedelta(hours=a.hours)
    try:
        pts = fetch(a.user, a.feed, since, until)
    except Exception as e:                                # network/HTTP: say so plainly
        sys.exit(f"could not fetch the feed: {e}")
    pts = [p for p in pts if p[0] >= since + timedelta(hours=a.skip_hours)]
    if not a.all:
        pts, info = trim_to_freezer(pts, a.ambient, a.cold, timedelta(minutes=a.settle_min))
        print(info)
    if len(pts) < 10:
        sys.exit(f"only {len(pts)} points of freezer data so far; let it log longer (or use --all)")

    span_h = (pts[-1][0] - pts[0][0]).total_seconds() / 3600
    gaps = [(pts[i][0], pts[i + 1][0]) for i in range(len(pts) - 1)
            if (pts[i + 1][0] - pts[i][0]) > timedelta(minutes=5)]
    vals = [v for _, v in pts]
    print(f"{len(pts)} points, {local(pts[0][0])} .. {local(pts[-1][0])} ({span_h:.1f} h), "
          f"min {min(vals):.1f}  max {max(vals):.1f}  median {statistics.median(vals):.1f} C")
    if gaps:
        print(f"note: {len(gaps)} gap(s) > 5 min in the data (power/WiFi); first at {local(gaps[0][0])}")

    base = rolling_median(pts, timedelta(hours=a.window_hours))
    cycles = find_cycles(pts, base, a.rise, a.end_margin, timedelta(minutes=a.merge_min))
    if not cycles:
        print(f"\nno excursion more than {a.rise:g} C above normal. Not enough time logged, or try --rise 1.5")
        return

    print(f"\n{'#':>2}  {'start':<11} {'end':<11} {'dur':>6}  {'normal':>7} {'peak':>6} {'at':<11} {'since prev':>10}")
    prev = None
    for i, c in enumerate(cycles, 1):
        dur = (c["end"] - c["start"]).total_seconds() / 60
        since_prev = f"{(c['start'] - prev).total_seconds() / 3600:.1f} h" if prev else "-"
        end = local(c["end"]) + ("+" if c.get("open") else "")
        print(f"{i:>2}  {local(c['start']):<11} {end:<11} {dur:>4.0f} m  {c['base']:>6.1f}  {c['peak']:>6.1f} "
              f"{local(c['peak_t']):<11} {since_prev:>10}")
        prev = c["start"]
    if len(cycles) > 1:
        gapsh = [(cycles[i]["start"] - cycles[i - 1]["start"]).total_seconds() / 3600 for i in range(1, len(cycles))]
        print(f"\n{len(cycles)} cycles: peak avg {statistics.mean(c['peak'] for c in cycles):.1f} C "
              f"(max {max(c['peak'] for c in cycles):.1f}), "
              f"avg every {statistics.mean(gapsh):.1f} h, avg length "
              f"{statistics.mean((c['end'] - c['start']).total_seconds() for c in cycles) / 60:.0f} min")
    if cycles[-1].get("open"):
        print("(+ = still in progress at the last data point)")
    print("\nPeak = air temperature at the probe, not the evaporator coil.")


if __name__ == "__main__":
    main()
