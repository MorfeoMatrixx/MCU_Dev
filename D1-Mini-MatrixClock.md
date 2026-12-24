# D1 mini (ESP8266) — 40×8 LED matrix clock

Port of the Arduino-Uno/Bluetooth `JLC_Arduino_Clock_LED_Matrix_AllScroll` clock to a **Wemos D1 mini**. NTP time, Open-Meteo weather (temperature + humidity), and a web page to push text into the scroll.

- Sketch: `~/Arduino/jlc_matrix_clock/jlc_matrix_clock.ino` (symlinked in `sketches/`)
- Desktop mockup of the behaviour (no hardware): `~/Arduino/jlc_matrix_clock/sim/matrix_sim.py`
- Web page source: `~/Arduino/jlc_matrix_clock/web/index.html` → `make_header.py` → `index_html.h`

## Behaviour

Clock `HH:MM` for 10 s (colon blinks 1 s on / 1 s off) → one scroll of `Dom 20-Dic   24C 60%   <messages>` → clock …

| Feature | How |
|---|---|
| Time | SNTP (`pool.ntp.org`, `time.google.com`), zone `<-03>3` (Buenos Aires, no DST). Re-syncs hourly by itself. |
| RTC backup | DS1307: read at boot (RTC holds UTC), written after every NTP sync. If absent the clock still works from NTP. |
| Weather | Open-Meteo, no key, every 30 min (retry 2 min); dropped from the scroll if WiFi is down or data is > 2 h old. Fetched only while the clock is showing (the TLS handshake stalls the loop for ~1 s). |
| Push text | Page field *Segundos*: message stays N seconds; empty = until cleared. A new push restarts the timers of all queued messages. Max 8 messages × 120 chars. Accents are folded to ASCII (the 5×7 font has none). |
| Clear | **Button on D6 to GND**, or the page's *Borrar todo*. Shows `CLR` for 0.7 s. |
| Speed | Page slider, 7–50 columns/s, default 20 (= the original 50 ms step). Saved to flash. |
| Brightness | Page slider 0–15 or Auto (LDR on A0, same mapping as the original sketch). Saved to flash. |
| WiFi | `secrets.h` is the default; the page's WiFi card stores new credentials in LittleFS (`/config.json`) and reconnects. If WiFi is down for 60 s the clock opens AP `MatrixClock-Setup` (pw `matrixclock`, page at `192.168.4.1`) and says so in the scroll. |
| Web | `http://clockmatrix.local` or the IP (scrolled once after each WiFi connect). Optional `WEB_TOKEN` in `secrets.h` → POSTs need header `X-Token` (page: Token field). |

## Christmas theme (simulator only, not in the firmware yet)

Designed in `sim/effects.py`; preview with `python3 sim/matrix_sim.py` (add `--date 2026-12-25` to fake the day, `--gif clock,tree,… out.gif 8` to render animated previews). Auto-active 1 Dec – 6 Jan; page card *Navidad* (hidden when the device reports no theme) picks Auto / Siempre / Apagado, toggles the lights and the scenes, and previews each scene.

| Effect | What it does |
|---|---|
| Lights | marching string of lights on the bottom row; only lights empty pixels because `g j p q y ,` descend into row 7 |
| Scenes | one per cycle between clock and scroll, rotating: **tree** (3 trees, blinking ornaments and star), **sleigh** (Santa + 2 reindeer, Rudolph's nose blinks, sparkle trail), **gift** (pulsing bow, sparkle bursts), **stars** (twinkles, star of Bethlehem, shooting stars), **fireworks** (only in the automatic rotation 1–6 Jan; the page button plays it any day: rockets, two-ring bursts, a four-burst finale, then the new-year number, e.g. `2027`) |
| Countdown | added to the scroll: `Faltan 2 dias para Navidad`, `Hoy es Nochebuena!`, `Feliz Navidad!`, `Faltan N dias para 2027`, `Feliz 2027!`, `Faltan N dias para Reyes`, `Feliz Dia de Reyes!` |

Porting later: sprites are small ASCII tables, scenes are pure functions of elapsed time, so they map directly to C++ in the non-blocking display loop. Cost to watch: one `dilate` per frame is cheap on 40×8, but the scene scheduler must not run during the weather fetch.

## Wiring (D1 mini)

| Part | Pin | Notes |
|---|---|---|
| MAX7219 CLK / DIN / CS | **D5** / **D7** / **D8** | hardware SPI (Uno 13/11/10). D8 must be low at boot — fine for the module's CS line. |
| MAX7219 VCC / GND | **5V** pin / G | USB 5 V; at brightness ≤ 8 the 5 modules draw well under 500 mA. |
| DS1307 SDA / SCL | **D2** / **D1** | **through an I²C level shifter**: the module is 5 V and its pull-ups go to VCC, which would put 5 V on the ESP pins. |
| LDR divider | **A0** | D1 mini A0 already has a 220k/100k divider (0–3.3 V → 0–1023). Re-check the Auto mapping with your divider. |
| Clear button | **D6** → GND | internal pull-up, no resistor needed. |

MAX7219 logic-high needs ≈ 3.5 V and the ESP gives 3.3 V: marginal but usually fine. **If the display glitches, add a 74AHCT125 on CLK/DIN/CS.**

## Build / flash

```bash
cd ~/Arduino/jlc_matrix_clock
cp secrets.example.h secrets.h      # edit WiFi (git-ignored); once only
python3 web/make_header.py          # only after editing web/index.html
arduino-cli compile --fqbn esp8266:esp8266:d1_mini --output-dir /tmp/mcm-build .
arduino-cli upload  --fqbn esp8266:esp8266:d1_mini -p /dev/ttyUSB0 --input-dir /tmp/mcm-build   # needs the user's OK
```

Libraries (installed 2026-12-20): Adafruit GFX 2.0.1, Adafruit BusIO 1.17.4, RTClib 2.1.4, ArduinoJson 7.4.3, and **Max72xxPanel** cloned from `github.com/markruys/arduino-Max72xxPanel` into `~/Arduino/libraries/` (not in the Arduino library index; legacy layout, no `library.properties`).

## Status

| Item | Status |
|---|---|
| Firmware compiles (`esp8266:esp8266:d1_mini`, core 3.1.2) | **tested** (2026-12-20): 512 KB image |
| Display / scroll / message-timer / speed logic | **tested in the desktop mockup only** (headless dump + GUI + curl against the mockup's identical API) |
| Web page rendering | **tested** in a browser against the mockup server; not served by the ESP yet |
| Christmas effects (lights, 5 scenes incl. fireworks, countdown) | **tested in the desktop mockup only**; not implemented in the firmware; sprite art is a first pass judged at LED resolution on screen, not on the real modules |
| Flash to the D1 mini | **untested** |
| MAX7219 at 3.3 V logic from the D1 mini | **untested** |
| NTP / DST-free Buenos Aires time on device | **untested** |
| Open-Meteo HTTPS fetch on the ESP8266 (BearSSL, `setInsecure`) | **untested** (the mockup's `--live` mode is also untested) |
| DS1307 read/write behind the level shifter | **untested** |
| LDR auto-brightness mapping | **untested** (mapping copied from the Uno sketch; divider differs) |
| Button on D6, `CLR` flash | **untested** |
| WiFi change from the page, fallback AP | **untested** |
| LittleFS persistence of speed/brightness/WiFi | **untested** |

## Bring-up order (suggested)

1. Flash, open serial at 115200: expect `RTC: found/not found`, `WiFi up: … <ip>`, `weather ok`.
2. Check the matrix shows the clock (glitchy → level shifter on CLK/DIN/CS).
3. Open the page, push a 20 s message, drag the speed slider, press the button.
4. Pull the router's WiFi: the clock keeps time (RTC / free-running), weather leaves the scroll, AP appears after 60 s.

## Not done yet (ideas)

OTA updates, captive-portal WiFi setup (the AP serves the normal page instead), persisting queued messages across reboots, rain/forecast data.
