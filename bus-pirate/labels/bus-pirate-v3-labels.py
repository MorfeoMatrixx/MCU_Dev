#!/usr/bin/env python3
"""Generate the Bus Pirate v3.6 connector labels as a real-size A4 sheet (SVG + PDF).

Units in the SVG are millimetres, so 1 user unit = 1 mm. Print the PDF at 100 % /
"Actual size" (never "fit to page"). The 100 mm bar on the sheet checks the scale.
Pin order assumed: 2x5 header with odd pins (1,3,5,7,9) in row A and even pins in row B.
Needs only rsvg-convert for the PDF.
"""
import subprocess
from pathlib import Path

OUT = Path(__file__).with_name("bus-pirate-v3-labels")
FONT = "DejaVu Sans Condensed, DejaVu Sans, sans-serif"
PITCH = 2.54

# pin number, name, alternate/primary functions, cable colour (as printed by the `v` command)
PINS = [
    (1, "GND", "0 V · ALL MODES", "#7b4a1e"),
    (2, "3V3", "+3.3 V OUT · W", "#d7261e"),
    (3, "5V", "+5 V OUT · W", "#f28c00"),
    (4, "ADC", "VOLTMETER 0-6 V · d", "#f2d200"),
    (5, "Vpu", "PULL-UP SUPPLY · P", "#1a9b3a"),
    (6, "AUX", "I/O · FREQ IN · PWM", "#1f5fd0"),
    (7, "CLK", "SCL · SCLK · SK", "#7a3fb0"),
    (8, "MOSI", "SDA · TX · OWD · DI", "#8a8a8a"),
    (9, "CS", "CS · RST", "#ffffff"),
    (10, "MISO", "RX · DO", "#111111"),
]
COLOUR_NAMES = ["brown", "red", "orange", "yellow", "green", "blue", "purple", "grey", "white", "black"]
MODES = [  # mode, CLK, MOSI, MISO, CS
    ("I2C", "SCL", "SDA", "-", "-"),
    ("SPI", "SCLK", "MOSI", "MISO", "CS"),
    ("UART", "-", "TX", "RX", "-"),
    ("1-WIRE", "-", "OWD", "-", "-"),
    ("2WIRE", "SCLK", "SDA", "-", "RST"),
    ("3WIRE", "SK", "DI", "DO", "CS"),
]

o = []
def add(s): o.append(s)
def text(x, y, s, size=1.6, bold=False, fill="#000", anchor="start", rot=None):
    t = f' transform="translate({x:.2f},{y:.2f}) rotate({rot})"' if rot is not None else f' x="{x:.2f}" y="{y:.2f}"'
    add(f'<text{t} font-family="{FONT}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" '
        f'fill="{fill}" text-anchor="{anchor}">{s}</text>')
def line(x1, y1, x2, y2, w=0.15, col="#000", dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{col}" stroke-width="{w}"{d}/>')
def rect(x, y, w, h, fill="none", stroke="#000", sw=0.15, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

add('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">')
rect(0, 0, 210, 297, fill="#fff", stroke="none")

# --- title and scale check ---------------------------------------------------
text(15, 14, "Bus Pirate v3.6: connector labels", 5, True)
text(15, 19.5, "Print at 100 % (Actual size). Check: the bar below must measure 100 mm and the comb 25.4 mm (10 pins).", 2.2)
for i in range(11):
    x = 15 + i * 10
    line(x, 24, x, 28 if i % 5 else 29, 0.2)
line(15, 24, 115, 24, 0.2)
text(118, 27, "100 mm", 2.2)
for i in range(11):
    x = 135 + i * PITCH
    line(x, 24, x, 27, 0.15)
line(135, 24, 135 + 10 * PITCH, 24, 0.15)
text(135 + 10 * PITCH + 2, 27, "10 × 2.54 mm", 2.2)

# --- header strips -----------------------------------------------------------
text(15, 40, "1. Board header strips (2.54 mm columns): cut out, lay beside the pin rows", 3, True)
STRIP_H, BAND, FS_P, FS_A = 36.0, 3.6, 1.95, 1.6
def strip(x0, y0, pins, pin_edge_bottom, name=None):
    w = 5 * PITCH
    rect(x0, y0, w, STRIP_H, "#fafafa", "#000", 0.12, "0.8,0.5")
    band_y = y0 + STRIP_H - BAND if pin_edge_bottom else y0
    rect(x0, band_y, w, BAND, "#e6e6e6", "none", 0)
    line(x0, band_y + (0 if pin_edge_bottom else BAND), x0 + w, band_y + (0 if pin_edge_bottom else BAND), 0.2)
    for i, (num, pname, alt, _c) in enumerate(pins):
        cx = x0 + (i + 0.5) * PITCH
        if i:
            line(x0 + i * PITCH, y0, x0 + i * PITCH, y0 + STRIP_H, 0.08, "#bbb")
        text(cx, band_y + BAND * 0.68, str(num), 1.7, True, anchor="middle")
        body = f'<tspan font-weight="bold" font-size="{FS_P}">{pname}</tspan>' \
               f'<tspan fill="#444" font-size="{FS_A}"> · {alt}</tspan>' if pin_edge_bottom else \
               f'<tspan fill="#444" font-size="{FS_A}">{alt} · </tspan>' \
               f'<tspan font-weight="bold" font-size="{FS_P}">{pname}</tspan>'
        if pin_edge_bottom:   # reads bottom to top, primary name next to the pins (bottom)
            ty, anchor = y0 + STRIP_H - BAND - 0.9, "start"
        else:                 # pins at the top: end the text at the top so the primary name is next to them
            ty, anchor = y0 + BAND + 0.9, "end"
        add(f'<text transform="translate({cx + 0.35 * FS_P:.2f},{ty:.2f}) rotate(-90)" font-family="{FONT}" '
            f'text-anchor="{anchor}">{body}</text>')
    if name:
        text(x0 + w / 2, y0 + STRIP_H + 3.2, name, 1.9, anchor="middle")

row_a = [p for p in PINS if p[0] % 2 == 1]
row_b = [p for p in PINS if p[0] % 2 == 0]
strip(15, 45, row_a, True, "ROW A (pins 1,3,5,7,9)")
strip(15 + 12.7 + 12, 45, row_b, False, "ROW B (pins 2,4,6,8,10)")
text(15, 45 + STRIP_H + 7.5, "Read upwards. Pin 1 (GND) is the left column. Row A goes ABOVE its pin row, row B BELOW its pin row", 1.7)
text(15, 45 + STRIP_H + 10.2, "(turn the sheet if your board has them the other way round). Pin-edge bands carry the pin numbers.", 1.7)

# real-size pin grid to compare with the board
gx, gy = 80, 62
text(gx, 50, "Real-size 2×5 pin grid:", 2)
text(gx, 53.5, "hold the board against it to check", 2)
for r in range(2):
    for c in range(5):
        add(f'<circle cx="{gx + 2 + c * PITCH:.2f}" cy="{gy + r * PITCH:.2f}" r="0.65" fill="#000"/>')
        text(gx + 2 + c * PITCH, gy - 1.6 + r * (PITCH + 4.4), str(1 + c * 2 + (1 - r) * 0 + (0 if r == 0 else 1)), 1.4, anchor="middle")
text(gx, gy + 7.2, "top row: 1 3 5 7 9, bottom row: 2 4 6 8 10", 1.6)

# --- probe cable legend ------------------------------------------------------
cy0 = 110
text(15, cy0 - 4, "2. Probe cable legend (10 wires, in pin order)", 3, True)
rect(15, cy0, 110, 6 + 10 * 5.2, "#fff", "#000", 0.15, "0.8,0.5")
text(17, cy0 + 4.2, "wire", 1.8, True); text(27, cy0 + 4.2, "colour", 1.8, True)
text(44, cy0 + 4.2, "primary", 1.8, True); text(64, cy0 + 4.2, "alternate / other functions", 1.8, True)
for i, (num, pname, alt, col) in enumerate(PINS):
    y = cy0 + 6 + i * 5.2
    line(15, y, 125, y, 0.1, "#999")
    text(19, y + 3.6, str(num), 2.3, True, anchor="middle")
    rect(26, y + 0.7, 7, 3.8, col, "#000", 0.15)
    text(35, y + 3.5, COLOUR_NAMES[i], 1.7, fill="#333")
    text(44, y + 3.6, pname, 2.4, True)
    text(64, y + 3.5, alt, 1.9, fill="#222")
text(15, cy0 + 6 + 10 * 5.2 + 4, "Colours are the ones the firmware prints with the v command (v6.1). Check wire 1 on your cable.", 1.7)

# --- mode quick card ---------------------------------------------------------
my = 190
text(15, my - 4, "3. Which pin does what, per mode", 3, True)
rect(15, my, 100, 6 + len(MODES) * 5.2, "#fff", "#000", 0.15, "0.8,0.5")
heads = ["mode", "CLK", "MOSI", "MISO", "CS"]
xs = [17, 47, 63, 80, 98]
for h, x in zip(heads, xs):
    text(x, my + 4.2, h, 1.9, True)
for j, row in enumerate(MODES):
    y = my + 6 + j * 5.2
    line(15, y, 115, y, 0.1, "#999")
    for k, (v, x) in enumerate(zip(row, xs)):
        text(x, y + 3.6, v, 2.1, bold=(k == 0), fill="#000" if v != "-" else "#999")
text(15, my + 6 + len(MODES) * 5.2 + 4, "Always: GND, 3V3/5V (W), ADC (d), Vpu (P), AUX. Pins named after the Bus Pirate, not the target.", 1.7)
text(15, my + 6 + len(MODES) * 5.2 + 7, "Bus Pirate TX is the MOSI pin (to the target's RX); RX is the MISO pin.", 1.7)

# --- footer ------------------------------------------------------------------
text(15, 280, "Tested on this unit (2026-11-28): I2C mode (CLK = SCL, MOSI = SDA), power, pull-ups, Vpu, pin read-out.", 1.7)
text(15, 283.5, "Other alternate names come from the Bus Pirate v3 docs and are not tested here. Source: MCU_DEV/bus-pirate/labels/bus-pirate-v3-labels.py", 1.7)
add("</svg>")

OUT.with_suffix(".svg").write_text("\n".join(o))
subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(OUT.with_suffix(".pdf")), str(OUT.with_suffix(".svg"))], check=True)
print("wrote", OUT.with_suffix(".svg"), OUT.with_suffix(".pdf"))

# --- strips only, 5.5 in x 4.3 in sticker sheet, 1:1 --------------------------------
W, H = 5.5 * 25.4, 4.3 * 25.4
o.clear()
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" viewBox="0 0 {W:.2f} {H:.2f}">')
rect(0, 0, W, H, fill="#fff", stroke="none")
strip(10, 10, row_a, True)
strip(10 + 5 * PITCH + 8, 10, row_b, False)
add("</svg>")
STRIPS = OUT.with_name("bus-pirate-v3-header-strips")
STRIPS.with_suffix(".svg").write_text("\n".join(o))
subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(STRIPS.with_suffix(".pdf")), str(STRIPS.with_suffix(".svg"))], check=True)
print("wrote", STRIPS.with_suffix(".pdf"))
