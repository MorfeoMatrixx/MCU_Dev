# Handover: Bitlash on ATmega2560 (Mega 2560 Pro clone)

Date: 2026-11-02
Status: **smoke test done 2026-11-02**; results in [Bitlash-on-Mega2560.md](Bitlash-on-Mega2560.md). Remaining: peripheral user functions, SD-stored functions, keep-or-drop decision.

## Goal
Put spare ATmega boards to use with an interactive, REPL-like workflow (MicroPython is not an option on AVR). Trying Bitlash as a serial shell for bring-up and prototyping of peripherals.

## Hardware and preferences
- Target board: ATmega2560 "Pro" clone (Mega 2560 compatible, 8 KB SRAM, 256 KB flash, 4 KB EEPROM). Board in the IDE: "Arduino Mega or Mega 2560", processor ATmega2560.
- Preferred MCUs overall: RPi Pico, ESP32, ESP8266, Arduino AVRs.
- Preferred languages: MicroPython, Arduino C++.
- Peripherals typically used: small TFT screens (SPI and parallel), I2C OLED, 7-segment and alphanumeric LED displays, SD cards, WiFi, Bluetooth, serial.

## Findings about Bitlash
- Interpreter runs on the Arduino itself; commands typed over serial. C-like syntax, integer (`long`) values only, no objects.
- Footprint about 14 KB. Functions stored in EEPROM, flash, or SD card; a `startup` function runs at boot. `run fn,ms` is a background scheduler.
- On Mega 1280/2560, printing to pin 18 uses the Serial1 UART instead of software serial.
- Native C is exposed through user functions (`addBitlashFunction`), which is how peripherals (OLED, TFT, 7-seg) must be integrated.
- Caveats:
  - Unmaintained since Feb 2014; documented for Arduino 0022 to 1.5. May need patching for the modern core. Pinoccio has a fork with Print/Stream changes.
  - Function size limited by `STRVALSIZE` (default 120) in `src/bitlash.h`; max 256 registered C functions.
  - Software serial at higher baud rates is inaccurate (issue #22).
  - Assumes AVR/Arduino internals; not portable to ESP (issue #48).
- Alternatives considered: Forth (YAFFA, AmForth, FlashForth; the last two are from memory, unverified for 2560), Firmata/Telemetrix with Python on the PC, Arduino C++ with a serial command parser (SerialCommands, SimpleCLI, CmdMessenger).

## Decision
Try Bitlash on the Mega as a bring-up/interactive tool. Use C++ wrappers for any real peripheral.

## Setup steps (untested)
1. Download https://github.com/billroy/bitlash/zipball/master, then Sketch > Include Library > Add .ZIP Library.
2. Board: Arduino Mega or Mega 2560.
3. Sketch:
```cpp
#include "bitlash.h"

void setup(void) { initBitlash(57600); }
void loop(void)  { runBitlash(); }   // no delay() in loop
```
4. Terminal at 57600 baud, newline line endings. Expect the `bitlash here!` banner and a `>` prompt.
5. Smoke test:
```
> print "Hello, world!", millis()
> function toggle13 {d13=!d13;}
> function startup {pinmode(13,1); run toggle13,1000;}
> boot
```

## Next steps
- [x] (done, built unpatched) Compile and flash the minimal sketch; if the build fails on a modern IDE, capture the error and patch the library or try the Pinoccio fork.
- [x] (done) Verify the blink demo and the `startup` function persisting across reset.
- [ ] Write a first user function wrapping a peripheral (candidates: SSD1306 OLED over I2C, TM1637 7-segment) via `addBitlashFunction`.
- [ ] Try an SD-card-stored function.
- [ ] Decide if the setup is worth keeping versus Arduino C++ plus a command parser.

## Open questions
- ~~Does the clone use a CH340?~~ Yes: `1a86:7523`, `/dev/ttyUSB0`.
- Which peripheral should be wired first?

## Sources
- https://github.com/billroy/bitlash/wiki
- https://github.com/billroy/bitlash/wiki/userfunctions
- https://github.com/billroy/bitlash/wiki/printing
- https://github.com/billroy/bitlash/issues/7
- https://github.com/billroy/bitlash/issues/22
- https://github.com/billroy/bitlash/issues/37
- https://github.com/billroy/bitlash/issues/48
- https://github.com/billroy/bitlash/issues/64
- https://arduino.cc/playground/CommonTopics/InterpretedLanguages/
- https://learn.adafruit.com/alternative-languages-for-programming-samd-boards.md?view=all
