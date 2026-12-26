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
| Weather | **Observation first**: the METAR of Aeroparque Jorge Newbery (SABE, inside Buenos Aires city) from aviationweather.gov: real station, integer °C, humidity derived from the dewpoint; reports older than 3 h are ignored. The request uses `&hours=3` (newest report first): the service's default window is 1 h and the hourly report arrives a few minutes late, so without it the list was empty for ~10 min every hour and the clock briefly showed the fallback (seen live on 2026-12-25, fixed and verified on the device the same day). **Fallback**: Open-Meteo with the ICON model. Why not a single forecast model: at the same moment the models gave 25.4 / 25.6 / 26.0 / 26.9 / 28.1 / 29.0 °C for the same point, and the default "best match" ran 2 °C cooler than the station (27 °C, 79 %). Every 30 min (retry 2 min); dropped from the scroll if WiFi is down or the data is > 2 h old; the page shows the source. Fetched only while the clock is showing (the TLS handshake stalls the loop ~1 s). Parsing lives in `wx.h`, unit-tested on a PC (`sim/wxtest.cpp`: real reply, stale, empty, HTML error, implausible values). |
| Push text | Page field *Segundos*: message stays N seconds; empty = until cleared. Max 8 messages × 120 chars. Accents are folded to ASCII (the 5×7 font has none). Optional API parameters (all backwards compatible, see *Message ids and urgent alerts* below). |
| Message ids + urgent alerts | `POST /api/text` also takes `id` (replace that message in place, restart only its own timer) and `urgent=1` (interrupt the display now, scroll it `repeat` times, default 3). `POST /api/clear?id=…` removes one message. Running on the clock since 2026-12-26 (see Status). |
| Clear | **Button on D6 to GND**, or the page's *Borrar todo*. Button: shows `CLR` for 0.7 s, then scrolls the IP (see next row). |
| IP on the matrix | A dedicated scroll `IP 192.168.1.x` right after WiFi connects at power-on, after every reconnect, and after the clear button. If there is no WiFi it says `AP MatrixClock-Setup 192.168.4.1` (AP up) or `sin WiFi`. The IP is also printed on serial. |
| Status LED | Blue onboard LED (GPIO2/D4, active low) **lit while connected to WiFi**, off otherwise. (The user's standard for ESP modules.) D4 is therefore not free for other uses. |
| Speed | Page slider, 7–50 columns/s, default 20 (= the original 50 ms step). Saved to flash. |
| Brightness | Page slider 0–15 or Auto (LDR on A0, same mapping as the original sketch). Saved to flash. **Level 0 is the dimmest setting, not off**: the MAX7219 intensity register runs from 1/32 to 31/32 duty, so 0 still lights every pixel at ~3 % of the maximum. |
| Display off | Page checkbox *Pantalla apagada*, or `POST /api/brightness value=off` / `on`. Off = MAX7219 **shutdown mode** (blank, no LED current); time, WiFi, weather and OTA keep running. **Urgent alerts and the clear button wake it** (the button for its `CLR` flash + IP scroll, an alert for all its passes) and it goes dark again afterwards; the midnight greetings, the countdown and the automatic IP announcement on WiFi connect do not wake it. A number or `auto` also switches it back on; the stored level is kept. Saved to flash. |
| WiFi | `secrets.h` is the default; the page's WiFi card stores new credentials in LittleFS (`/config.json`) and reconnects. If WiFi is down for 60 s the clock opens AP `MatrixClock-Setup` (pw `matrixclock`, page at `192.168.4.1`) and says so in the scroll. The AP runs **AP-only** (a station that keeps scanning for its network steals the radio and the AP drops packets); the real WiFi is retried for 20 s every 5 min, never while a phone is connected to the AP, and saving credentials on the page triggers an immediate attempt. |
| OTA | ArduinoOTA on port 8266, password `OTA_PASS` from `secrets.h` (required, ≥ 8 chars: the build fails without it). The matrix shows `OTA` + a progress bar; on failure `ERR` for 2 s and the clock carries on. Speed, brightness and WiFi settings survive an update (LittleFS is a separate partition). The web page's Estado card shows the running firmware's build time. |
| Web | `http://clockmatrix.local` or the IP (scrolled once after each WiFi connect). Optional `WEB_TOKEN` in `secrets.h` → POSTs need header `X-Token` (page: Token field). |

## Christmas / New Year theme

Runs in the firmware (`fx.h`, a C++ port of `sim/effects.py`) and in the desktop simulator (`python3 sim/matrix_sim.py`; `--date 2026-12-25` fakes the day, `--gif clock,tree,… out.gif 8` renders previews). Theme **mode** on the page's *Navidad* card (stored in flash): *Auto* = 8 Dec – 6 Jan (8 Dec is the day the tree goes up in Argentina), *Siempre*, *Apagado*; the lights and the scenes can be switched off separately, and the card's buttons play any scene right now, on any day (`POST /api/scene name=tree|sleigh|gift|stars|fireworks`, `POST /api/theme mode=auto|on|off garland=0|1 scenes=0|1`).

| Effect | What it does |
|---|---|
| Lights | marching string of lights on the bottom row; only lights empty pixels because `g j p q y ,` descend into row 7 |
| Scenes | one per cycle between clock and scroll, rotating: **tree** (3 trees, blinking ornaments and star), **sleigh** (Santa + 2 reindeer, Rudolph's nose blinks, sparkle trail), **gift** (pulsing bow, sparkle bursts), **stars** (twinkles, star of Bethlehem, shooting stars), **fireworks** (only in the automatic rotation 1–6 Jan; the page button plays it any day: rockets, two-ring bursts, a four-burst finale, then the new-year number, e.g. `2027`) |
| New Year countdown | During the last 10 seconds of 31 Dec (23:59:50-23:59:59, theme on) the matrix shows the number **10, 9 … 1**, one per second, with the lights; at 00:00 the greeting `Feliz 2027 !!!` scrolls three times (see next row), then the normal cycle resumes. `POST /api/newyear` rehearses the whole sequence now on any date (10 s countdown, then the greeting). The status page reports `COUNTDOWN` while it shows. |
| Midnight greeting | When the clock sees the date turn to **25 Dec** or **1 Jan** (theme on), it interrupts whatever is showing and scrolls the greeting (`Feliz Navidad!` on 25 Dec, `Feliz 2027 !!!` on 1 Jan: the new-year text has a space before the `!!!`, as requested) **three times in a row**, then the normal cycle resumes. A reboot during the day stays quiet. `POST /api/greet` plays it on demand (today's text, so `Hoy es Nochebuena!` on 24 Dec). |
| Countdown | added to the scroll: `Faltan 2 dias para Navidad`, `Hoy es Nochebuena!`, `Feliz Navidad!`, `Faltan N dias para 2027`, `Feliz 2027!`, `Faltan N dias para Reyes`, `Feliz Dia de Reyes!` |

**Firmware design.** All drawing goes into a 40-byte framebuffer (`fxBuf`) that `present()` copies to the panel only when it changed: the effects must read pixels back, which `Max72xxPanel` does not allow. Text uses the same 5×7 glyph table as Adafruit_GFX (checked byte-identical for ASCII 32–126). Scenes are stateless functions of the elapsed time with hash-based "randomness" (no per-scene state in RAM); the display loop stays non-blocking (clock → scene → scroll). `sim/fx_check.py` compiles `fx.h` on the PC and compares it with the simulator: tree and gift frames, clock text with the lights, and the holiday text for every day of 2026–2028 match exactly (the sleigh, stars and fireworks use different random generators, so they are only checked by eye on a GIF).

## Message ids and urgent alerts

For automations (Home Assistant). Everything is optional: a request without the new parameters behaves exactly as before. The logic lives in `msgq.h` (fixed buffers, no heap) and is tested on a PC.

| Request | Effect |
|---|---|
| `POST /api/text text=…` | as always: appended to the scroll, until cleared; with `secs=N` for N seconds. An anonymous push restarts the timers of the **anonymous** timed messages. |
| `… id=door` | **replaces** the message with that id in place (no duplicate) or appends it; restarts **only its own timer**. 1–16 chars `[A-Za-z0-9_-]`, else 400. Lets an automation refresh a status message every minute without piling up copies or keeping other messages alive. |
| `… urgent=1 [repeat=1..5]` | interrupts whatever is showing (clock, scene, scroll) and scrolls the text `repeat` times (default 3), then resumes. Several alerts queue (3 pending, oldest dropped) and play back to back. |
| `POST /api/clear` | as always: removes all messages (and pending alerts). The button does the same. |
| `POST /api/clear id=door` | removes only that message; an unknown id is harmless (200); a malformed id is 400. |

An urgent message is a **one-shot** (not stored) unless it also has `secs` or an `id`, so a doorbell never stays on the display by accident. `GET /api/status` lists `id` for each message (`null` for anonymous ones), the number of pending `alerts`, and reports `state: "ALERT"` while an alert is on screen. Not covered by an alert: the 10-second New Year countdown, the `CLR` flash and a running midnight greeting take priority; the weather fetch (clock phase, every 30 min) can delay an alert by 1–3 s.

## Wiring (D1 mini)

The old module the harness was built for, and the board that replaces it (pin labels as printed). The seller's photo of the D1 mini Pro says "4M", but the chip is really 16 MB (see Build / flash).

| Old: ATmega328 "extra core" ([full size](ATMEGA328_ExtraCore.jpg)) | New: Wemos D1 mini Pro ([full size](Wemos_D1_Mini-Pro_4MB.png)) |
|---|---|
| <img src="ATMEGA328_ExtraCore.jpg" alt="ATmega328 extra core module with pin labels" width="380"> | <img src="Wemos_D1_Mini-Pro_4MB.png" alt="Wemos D1 mini Pro, front and back, with pin labels" width="260"> |

| Part | Pin | Notes |
|---|---|---|
| MAX7219 CLK / DIN / CS | **D5** / **D7** / **D8** | hardware SPI (Uno 13/11/10). D8 must be low at boot — fine for the module's CS line. |
| MAX7219 VCC / GND | **5V** pin / G | USB 5 V; at brightness ≤ 8 the 5 modules draw well under 500 mA. |
| DS1307 SDA / SCL | **D2** / **D1** | **through an I²C level shifter**: the module is 5 V and its pull-ups go to VCC, which would put 5 V on the ESP pins. |
| LDR divider | **A0** | D1 mini A0 already has a 220k/100k divider (0–3.3 V → 0–1023). Re-check the Auto mapping with your divider. |
| Clear button | **D6** → GND | internal pull-up, no resistor needed. |

MAX7219 logic-high needs ≈ 3.5 V and the ESP gives 3.3 V: marginal but usually fine. **If the display glitches, add a 74AHCT125 on CLK/DIN/CS.**

### The MAX7219 display modules

The five 8×8 modules are daisy-chained: the D1 mini connects only to the **input header of the first module** (`VCC GND DIN CS CLK`, in that order along the header); each module's output header (`VCC GND DOUT CS CLK`) feeds the next module's input, with DOUT → DIN. In the schematic of a module of this type, `CLK` and `CS` (LOAD) run straight through the chain while data (`DIN` → `DOUT`) is passed from chip to chip, which is why the sketch declares five horizontal displays on a single CS pin. Reference images (third-party, from circuitdigest.com):

| Module pinout ([full size](MAX7219-Based-LED-Dot-Matrix-Display-Module-Pinout.webp)) | Module schematic ([full size](MAX7219-LED-Dot-Matrix-Display-Module-Circuit-Diagram.png)) |
|---|---|
| <img src="MAX7219-Based-LED-Dot-Matrix-Display-Module-Pinout.webp" alt="MAX7219 8x8 module pinout: input and output headers" width="330"> | <img src="MAX7219-LED-Dot-Matrix-Display-Module-Circuit-Diagram.png" alt="MAX7219 module schematic: MAX7219CNG, 8x8 matrix, JP1 input and JP2 output headers" width="430"> |

## Build / flash

**Feature flags** at the top of the sketch: `ENABLE_LDR` and `ENABLE_RTC` (default **0** for the first bring-up with only the display wired). A disabled part's pins are never touched: no `Wire`/I²C init, no `A0` reads, "Auto (LDR)" is refused and hidden on the page, brightness stays at a fixed level 3. Override per build without editing the file:
`arduino-cli compile … --build-property "compiler.cpp.extra_flags=-DENABLE_LDR=1 -DENABLE_RTC=1"`. All four combinations compile (0 errors, 0 warnings). The boot log prints `features: LDR off, RTC off`.

**The board** is a D1 mini **Pro** (CP2104 USB bridge, `/dev/ttyUSB0`). `esptool flash-id` reports **16 MB** flash (JEDEC `5e 4018`) although the product photo said "4M". The `d1_mini` target (4 MB layout) runs fine on it; the rest of the chip is simply unused. The factory contents of the first 4 MB (everything the build overwrites) are saved in `~/Arduino/jlc_matrix_clock/backup/d1minipro-factory-first4MB.bin` (git-ignored). Reading beyond 4 MB failed at 921600 baud ("serial data stream stopped"), so the upper 12 MB are not backed up (untouched by this layout).

```bash
cd ~/Arduino/jlc_matrix_clock
cp secrets.example.h secrets.h      # edit WiFi (git-ignored); once only
python3 web/make_header.py          # only after editing web/index.html
arduino-cli compile --fqbn esp8266:esp8266:d1_mini --output-dir /tmp/mcm-build .
arduino-cli upload  --fqbn esp8266:esp8266:d1_mini -p /dev/ttyUSB0 --input-dir /tmp/mcm-build   # needs the user's OK
```

**Over the air** (after one USB flash of a build that contains OTA, from then on no cable needed; needs the user's OK like any flash):

```bash
cd ~/Arduino/jlc_matrix_clock
arduino-cli compile --fqbn esp8266:esp8266:d1_mini --output-dir /tmp/mcm-build .
OTA_PASS=$(sed -n 's/^#define OTA_PASS *"\([^"]*\)".*/\1/p' secrets.h)
python3 ~/.arduino15/packages/esp8266/hardware/esp8266/3.1.2/tools/espota.py \
    -i clockmatrix.local -p 8266 --auth="$OTA_PASS" -f /tmp/mcm-build/jlc_matrix_clock.ino.bin
```

`espota.py` is the very tool the core's own upload recipe runs; the core declares no password field for `arduino-cli upload` (not tried), so the direct call is the reliable route. If `clockmatrix.local` does not resolve, use the IP shown in the scroll after a WiFi connect. Afterwards check the *Firmware* line on the page: its build time must have changed. A build that crash-loops cannot be fixed over the air: reflash it over USB. If the clock's WiFi is down it opens its own AP, and OTA works over that too (`-i 192.168.4.1`).

Libraries (installed 2026-12-20): Adafruit GFX 2.0.1, Adafruit BusIO 1.17.4, RTClib 2.1.4, ArduinoJson 7.4.3, and **Max72xxPanel** cloned from `github.com/markruys/arduino-Max72xxPanel` into `~/Arduino/libraries/` (not in the Arduino library index; legacy layout, no `library.properties`).

## Status

| Item | Status |
|---|---|
| Firmware compiles (`esp8266:esp8266:d1_mini`, core 3.1.2) | **tested** (2026-12-20): 512 KB image |
| Display / scroll / message-timer / speed logic | **tested in the desktop mockup only** (headless dump + GUI + curl against the mockup's identical API) |
| Web page rendering | **tested** in a browser against the mockup server; not served by the ESP yet |
| Christmas effects in the firmware (lights, 5 scenes incl. fireworks, countdown, theme API and page card) | **running on the device** (2026-12-24, sent over the air, 533 KB, RAM 43%): every scene starts from the API and runs its designed duration (tree 8 s, sleigh 5.7, gift 7, stars 8, fireworks 10), an automatic cycle goes clock 10 s → scene → scroll with the rotation tree → sleigh → gift → stars (fireworks skipped outside 1–6 Jan), theme mode / lights / scenes switches take effect. The C++ code matches the simulator on the PC (`fx_check.py`). **How it looks on the matrix** and whether the theme settings survive a reboot were **not checked from the session** (the display is not visible to Claude; USB was unplugged before the reboot test) |
| Message ids, urgent alerts, clear by id | **running on the device** (flashed over the air 2026-12-26, 540.9 KB, RAM 45 %). **Tested on the real clock through the API**: legacy pushes unchanged; id push twice = one message replaced in place; bad ids rejected (400); clear by id removes just that one, an unknown id is harmless; plain clear still clears all; urgent starts within 0.02 s, 3 passes = 9.6 s (expected 9.8), one-shot (not stored); `repeat=1` = one pass; urgent + `secs` also stored; two alerts play as one unbroken 4.8 s run; an urgent push interrupts a running scene in 0.02 s; clear drops pending alerts (the alert already playing finishes its passes). Before the flash: 42 PC unit tests, 5,000 random operations identical in C++ and the simulator, all 48 combinations of the decision table, and the same HTTP flow against the simulator. **How it looks on the matrix was not checked from the session** |
| Display off (shutdown mode, wake on alerts and the button) | **running on the device** (flashed over the air 2026-12-26, 542.6 KB). **Tested on the real clock through the API**: `value=off` -> `display: off`, `lit: false`, stored brightness kept; it stays dark while idle; an urgent alert lights it (latency 0.06 s, lit during all 42 samples of the alert, no dark gap between two chained alerts) and it goes dark again afterwards; `value=on` restores the stored level; level 0 stays lit (dimmest, not off); `abc`, `16` and empty are 400 with nothing changed; a number while off switches it on; `auto` is still refused (no LDR). **Tested through the page**: ticking *Pantalla apagada* turned the display off, unticking turned it on at brightness 3. Before the flash: 14 PC unit tests, C++/simulator parse comparison of 26 inputs, simulator HTTP flow. **Not tested**: the physical button waking an off panel (needs a real press), whether the off state survives a power cycle (the setting is saved to flash like brightness, but not power-cycled yet), and how it looks on the matrix. Behaviour change: any non-numeric `value` used to be accepted as level 0 (it is now a 400) |
| Midnight greeting (3 scrolls) | the 3-repeat behaviour **tested on the device** via `/api/greet` (2026-12-24: 19.0 s of continuous scroll = 3 passes of `Hoy es Nochebuena!`, then the clock). The automatic trigger **fired live at 00:00 on 25 Dec 2026**: the state log shows the display in SCROLL from 23:59:50 until exactly 00:00:16, i.e. 16 s = 3 passes of `Feliz Navidad!` starting at midnight, then the clock and the normal scene rotation. The text itself is not visible through the API, only the timing |
| New Year countdown + greeting | **tested on the device** with the rehearsal (2026-12-24): 10.1 s of `COUNTDOWN`, then 15.8 s of scrolling = 3 passes of `Feliz 2027 !!!`, then the clock. The real-time condition (31 Dec 23:59:50-59) was checked on the PC for 960 individual seconds around four dates (`fx_check.py`); it cannot run live until 31 Dec 2027 |
| OTA build (ArduinoOTA + progress bar + password guard) | **compiles** (2026-12-24, 524 KB of the 1019 KB limit); the guard was checked to reject a missing and a too-short `OTA_PASS`; **OTA tested on the device** (2026-12-24): 520 KB sent over WiFi, clock back in ~4 s on the new build, settings kept. (`espota.py -r` prints thousands of progress characters: leave it off) |
| Flash to the D1 mini (USB, bare board, flags LDR/RTC off) | **tested** (2026-12-24): hash verified, boots; serial log shows banner, build stamp and `features` line |
| IP announcement on the matrix, status LED, button IP | serial side **tested** (2026-12-24: `IP 192.168.1.173` printed right after `WiFi up`; one weather fetch at boot); matrix scroll, button path and LED **untested** (display and button not wired; the user can eyeball the LED) |
| Fallback AP | **tested** (2026-12-24, no WiFi configured): `MatrixClock-Setup` appears ~60 s after boot (WPA2, channel 1, full signal); **tested** (2026-12-24): the first build (AP+STA) delivered the page cut off on a phone; after switching to AP-only with retry bursts it loads fully; WiFi credentials set from the page on the phone joined the home network |
| Chip / flash identification | **tested** (2026-12-24): ESP8266EX, 26 MHz crystal, **16 MB** flash (photo said 4M) |
| MAX7219 at 3.3 V logic from the D1 mini | **untested** |
| NTP / DST-free Buenos Aires time on device | **tested** (2026-12-24): page shows the correct local time, source NTP |
| Web page and API on the LAN | **tested** (2026-12-24): 25/25 complete fetches of the 8 KB page from the PC (~60 ms), `clockmatrix.local` resolves, message push/clear via API, status JSON |
| Weather over HTTPS on the ESP8266 (BearSSL, `setInsecure`) | **tested** (2026-12-24): Open-Meteo worked first (`29.9C 59%`); after the user saw the clock 2 °C below their reference, the source was switched to the Aeroparque METAR and verified on the device: it reported 26 °C / 83.6 % (`src: METAR SABE`) against the live report 26 °C, dewpoint 23 °C (= 84 %). The Open-Meteo fallback path on the device and the "report older than 3 h" path are covered only by the PC parser tests (`sim/wxtest.cpp`), not by a forced failure on the clock |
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

captive-portal WiFi setup (the AP serves the normal page instead), persisting queued messages across reboots, rain/forecast data.
