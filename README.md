# MCU_DEV — daily microcontroller development

How to *use* the toolchain once it's installed. Installing/repairing the toolchain (scripts, udev, menu, fixes) lives in `~/Linux_RPi/EE_Apps_Installation/` — start there if something is missing: run `~/Linux_RPi/EE_Apps_Installation/mcu-verify.sh`.

## Which tool for which target

| Target | Build | Flash / upload | Doc | Status |
|---|---|---|---|---|
| ATtiny85 / 84 (USBasp) | `arduino-cli` + ATTinyCore | `arduino-cli … -P usbasp`, or `avrdude -B 125kHz` on a 1 MHz chip | [ATtiny85-USBasp-Programming.md](ATtiny85-USBasp-Programming.md) | **tested end to end** |
| **Arduino Pro Micro** / Leonardo-class (ATmega32U4) | `arduino-cli` (`arduino:avr:leonardo`) | `arduino-cli upload -p <port>` (USB bootloader) | [Arduino-Pro-Micro.md](Arduino-Pro-Micro.md) | **tested end to end** (2026-11-01): upload, serial heartbeat and LEDs all confirmed |
| Arduino Pro Mini (ATmega328P, via FT232 adapter) | `arduino-cli` (`arduino:avr:pro:cpu=16MHzatmega328`) | `arduino-cli upload -p /dev/ttyUSB0` | [Arduino-Pro-Mini.md](Arduino-Pro-Mini.md) | **tested end to end** (2026-11-01): signature read, upload, D13 breathing confirmed |
| Digispark (ATtiny85 USB dongle, Micronucleus) | `arduino-cli` (`ATTinyCore:avr:attinyx5micr`) | `micronucleus --run` (plug in when prompted) | [Digispark.md](Digispark.md) | **tested end to end** (2026-11-01): micronucleus upload, P1 breathing confirmed; bootloader upgrade 1.6→2.5 tested |
| **Mega 2560 PRO** (EGBO, ATmega2560 + CH340) | `arduino-cli` (`arduino:avr:mega:cpu=atmega2560`) | `arduino-cli upload -p /dev/ttyUSB0` | [Arduino-Mega-2560-Pro.md](Arduino-Mega-2560-Pro.md) | **tested** (2026-11-02): upload, serial ID, LED flashes and D13 breathing all confirmed; ISP untested |
| **Bitlash** shell on Mega 2560 PRO (interactive serial REPL for AVR) | `arduino-cli` + Bitlash library (`~/Arduino/libraries/bitlash`) | `arduino-cli upload -p /dev/ttyUSB0`; talk with `tools/bl.py` at 57600 | [Bitlash-on-Mega2560.md](Bitlash-on-Mega2560.md) | **tested** (2026-11-02): banner, print, background `run`, EEPROM `startup` persistence, LED blink confirmed; peripherals/SD untested |
| Other AVR (Uno, Nano, ATmega) | `arduino-cli` (`arduino:avr`) | `arduino-cli upload`, `avrdude` | [Arduino-CLI-and-Boards.md](Arduino-CLI-and-Boards.md) | core installed (same flow as Pro Micro), not yet used |
| **Wemos D1 mini** (ESP8266) — 40×8 MAX7219 LED-matrix clock (NTP, weather, web push) | `arduino-cli` (`esp8266:esp8266:d1_mini`) | `arduino-cli upload -p /dev/ttyUSB0` | [D1-Mini-MatrixClock.md](D1-Mini-MatrixClock.md) | **flashed (USB, then over the air) and running with the display wired** (2026-12-24): WiFi/NTP, weather, web page, OTA and the Christmas effects (lights, 5 scenes, countdown) run on the device; LDR and RTC (feature flags off) **untested**; how the effects look on the matrix was judged by the user, not logged |
| ESP32 / ESP8266 | `arduino-cli` or PlatformIO | `esptool`, `arduino-cli upload` | [Tool-Cheatsheet.md](Tool-Cheatsheet.md) | cores installed, not yet used |
| **ESP-01** (ESP8266EX, CH340 adapter) + ESPHome | `esphome compile` (pipx) | `esphome run … --device esp01-test.local` (OTA), first flash `esphome upload --device /dev/ttyUSB0` | [ESP01-ESPHome.md](ESP01-ESPHome.md) | **tested** (2026-11-23): flash backup, serial flash, Wi-Fi join, onboard LED; `power_on` event tested on the second module; onboard LED on GPIO1 tested; button presses, relay and GPIO2 "LED" switch **untested** (no hardware wired yet); second module `esp02-test` has 512 KB flash, USB updates only |
| **HDC1080** temp/humidity sensor (I2C, 0x40) via Bus Pirate v3.6 | — (exploration with pyserial; no sketch) | Bus Pirate terminal commands at 115200, `/dev/ttyUSB0` | [HDC1080-BusPirate.md](bus-pirate/HDC1080-BusPirate.md) | **tested** (2026-11-28): scan, ID registers, T/RH reads, 20-minute log; config-register writes, Arduino sketch and 400 kHz **untested**; Vpu wire was not making contact (read 2.3 V) |
| STM32 (ST-Link) | `arduino-cli` (STM32 core) or PlatformIO | `st-flash`, `openocd`, `dfu-util` | [Tool-Cheatsheet.md](Tool-Cheatsheet.md) | core installed, not yet used |
| Maple Mini | Arduino IDE 1.8.19 + Arduino_STM32 (GUI, laptop) | `dfu-util` | [Maple-Mini-DFU.md](Maple-Mini-DFU.md) | not yet used |
| Teensy 2/3 | `arduino-cli` (`teensy:avr`) | `teensy_loader_cli` | [Teensy.md](Teensy.md) | core installed, not yet used |
| MicroPython boards (Pico, ESP) | — | `mpremote`, Thonny (laptop) | [Serial-and-REPL.md](Serial-and-REPL.md) | not yet used |

## Files
- [Tool-Cheatsheet.md](Tool-Cheatsheet.md) — one-liners for every installed tool (also shown by the "MCU Toolbox" menu entry)
- [Arduino-CLI-and-Boards.md](Arduino-CLI-and-Boards.md) — board index URLs, core IDs, FQBNs, config pitfalls
- [Serial-and-REPL.md](Serial-and-REPL.md) — serial ports, `serial-capture`, picocom/minicom, mpremote
- [ATtiny85-USBasp-Programming.md](ATtiny85-USBasp-Programming.md) — wiring, speed rule, fuses, workflow
- [Arduino-Pro-Micro.md](Arduino-Pro-Micro.md) — USB bootloader upload, USB IDs, LEDs, recovery
- [Digispark.md](Digispark.md) — Micronucleus USB upload, P1 LED, USB serial (DigiCDC, needs a one-word patch), autobaud finders (baudfinder for `U`, baudscan for ordinary text)
- [Arduino-Pro-Mini.md](Arduino-Pro-Mini.md) — FT232 adapter wiring, auto-reset upload, D13 LED
- [Arduino-Mega-2560-Pro.md](Arduino-Mega-2560-Pro.md) — CH340 upload, D13 breathing; [Bitlash-on-Mega2560.md](Bitlash-on-Mega2560.md) — interactive serial shell; `tools/bl.py` sends Bitlash commands non-interactively; `tools/usb-serial-list.sh` (also on PATH from `~/bin`) lists USB serial devices
- [HDC1080-BusPirate.md](bus-pirate/HDC1080-BusPirate.md) — Bus Pirate v3.6 I2C wiring (Vpu pin), scan, identifying an unknown sensor from its ID registers, HDC1080 reads and a 20-minute log
- [Bus-Pirate-v3.md](bus-pirate/Bus-Pirate-v3.md) — Bus Pirate v3.6 summary and command cheat-sheet (modes, pins, system commands, bus syntax, per-mode quick sheets; tested vs docs-only marked)
- `bus-pirate/labels/bus-pirate-v3-header-strips.pdf` — only the two header strips, 1:1 on a 5.5 x 4.3 in sticker sheet
- `bus-pirate/labels/bus-pirate-v3-labels.pdf` — real-size A4 print: Bus Pirate header strips (2.54 mm columns), probe-cable legend, pin function per mode; regenerate with `bus-pirate/labels/bus-pirate-v3-labels.py`
- [I2C-Probe.md](bus-pirate/I2C-Probe.md) — `pirate-i2c-probe`: Bus Pirate I2C scan that identifies chips from an offline knowledge base (`bus-pirate/mcu-i2c-devices.txt`, about 100 sensors, IMUs, displays, expanders); read-only ID probes, output devices protected
- [Maple-Mini-DFU.md](Maple-Mini-DFU.md), [Teensy.md](Teensy.md) — board-specific notes
- `_archive/` — superseded early docs/scripts (`*.OLD`), kept for reference only

## Sketches

`sketches/` holds one **symlink per sketch folder**; the real files stay in `~/Arduino/<name>/` (the single source of truth, with its own git repo there). Git stores these links as paths only, so the sketch history lives in the `~/Arduino` repo, not here. Wi-Fi/MQTT credentials (`secrets.h`) and `libraries/` are git-ignored there.

| Sketch | Target | What it does | Doc |
|---|---|---|---|
| `blink_p1` | ATtiny85 @ 8 MHz | blink the LED on PB1 | [ATtiny85-USBasp-Programming.md](ATtiny85-USBasp-Programming.md) |
| `blink_p3_p4` | ATtiny85 @ 1 MHz | alternate LEDs on PB3 / PB4 | [ATtiny85-USBasp-Programming.md](ATtiny85-USBasp-Programming.md) |
| `digispark_breathe` | Digispark | P1 LED breathing | [Digispark.md](Digispark.md) |
| `baudfinder`, `baudscan` | Digispark | autobaud finders (`U` character / ordinary text) | [Digispark.md](Digispark.md) |
| `promicro_test`, `promicro_breathe`, `promicro_breathe_plot` | Pro Micro | upload test, RX/TX LED breathing, Serial Plotter variant | [Arduino-Pro-Micro.md](Arduino-Pro-Micro.md) |
| `promini_breathe` | Pro Mini | D13 breathing (Timer1 PWM) | [Arduino-Pro-Mini.md](Arduino-Pro-Mini.md) |
| `mega2560_test`, `mega2560_breathe` | Mega 2560 PRO | upload test, D13 breathing | [Arduino-Mega-2560-Pro.md](Arduino-Mega-2560-Pro.md) |
| `mega2560_bitlash` | Mega 2560 PRO | Bitlash serial shell | [Bitlash-on-Mega2560.md](Bitlash-on-Mega2560.md) |
| `led_tune` | ESP-12 module | RGB LED colour tuning over serial, driven by `tools/mcu-led-tune.sh` | — |
| `freezer_temp`, `fridge_temp` | ESP-12 (ESP8266) | up to two DS18B20 probes + RGB status LED, publish to Home Assistant MQTT and Adafruit IO; credentials in `secrets.h` (not in git) | — (status not recorded in these docs) |
| `jlc_matrix_clock` | D1 mini (ESP8266) | 40×8 MAX7219 clock: NTP time, Open-Meteo temp/humidity, web page to push scrolling text, DS1307 backup, clear button; WiFi in `secrets.h` (not in git); desktop mockup in `sim/` | [D1-Mini-MatrixClock.md](D1-Mini-MatrixClock.md) |

The first freezer version that ran in the freezer is kept as `esp12-recovery/freezer_temp_v1-running-in-freezer.ino.bak` (the `.bak` is git-ignored). Test status for the board sketches is in the Status column of the tool table above.

## Adding a new chip or board
Copy `ATtiny85-USBasp-Programming.md` as a template (wiring → pin numbers → speed/fuses → workflow → troubleshooting), add a row to the table above, and record **what was actually tested** vs. assumed.
