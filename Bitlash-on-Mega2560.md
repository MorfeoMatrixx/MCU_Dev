# Bitlash on the Mega 2560 PRO — interactive serial shell

Tested **2026-11-02** on the EGBO Mega 2560 PRO (see [Arduino-Mega-2560-Pro.md](Arduino-Mega-2560-Pro.md)). Bitlash is a small interpreter that runs on the AVR; you type commands over serial (C-like syntax, `long` integers only). It is the closest thing to a REPL on AVR (MicroPython is not available). Background and the original research: [Bitlash HANDOVER.md](Bitlash%20HANDOVER.md).

## 1. Install (done)

- Source: `https://github.com/billroy/bitlash` (original, zipball of master, ~770 KB; library v2.0, © 2013 Bill Roy). Unpacked to `~/Arduino/libraries/bitlash`. It is **not** in the Arduino Library Manager.
- Old-style library layout (no `library.properties`); `bitlash.cpp` pulls in `src/*.c`. **Builds unpatched** on `arduino:avr` 1.8.8, so the Pinoccio fork was not needed (not evaluated; its differences could not be verified).

## 2. Sketch and build

`~/Arduino/mega2560_bitlash/mega2560_bitlash.ino`:

```cpp
#include "bitlash.h"
void setup(void) { initBitlash(57600); }
void loop(void)  { runBitlash(); }   // no delay() in loop
```

```bash
arduino-cli compile -b arduino:avr:mega:cpu=atmega2560 --output-dir <scratch> ~/Arduino/mega2560_bitlash
arduino-cli upload  -b arduino:avr:mega:cpu=atmega2560 -p /dev/ttyUSB0 --input-dir <scratch> ~/Arduino/mega2560_bitlash
```

Footprint: 17156 B flash (6%), 1918 B RAM (23%); 6173 bytes free at the prompt.

## 3. Talking to it

**57600 baud**, CR/LF line endings. Opening the port resets the board (DTR), so a command sent immediately is lost. Use [tools/bl.py](tools/bl.py), which waits for the banner:

```bash
tools/bl.py 'print "Hello, world!", millis()' 'ps'
```

For interactive use (not unattended): picocom/minicom at 57600 — see [Serial-and-REPL.md](Serial-and-REPL.md).

## 4. Smoke test (all tested 2026-11-02)

| Test | Result |
|---|---|
| Banner | `bitlash here! v2.0 (c) 2013 Bill Roy -type HELP- 6173 bytes free`, then `>` |
| `print "Hello, world!", millis()` | `Hello, world! 1803` |
| `function toggle13 {d13=!d13;}`, `pinmode(13,1)`, `run toggle13,1000` | `d13` alternates 1/0, `ps` lists `0: toggle13`; **LED blinking at 1 Hz confirmed by the owner** |
| `function startup {pinmode(13,1); run toggle13,1000;}` then reset | `ls` shows both functions, `toggle13` running with no commands sent: **`startup` persists across reset** |

## 5. Notes and caveats

- Functions (including `startup`) live in **EEPROM** and survive reflashing other sketches. Clear with `function startup {}` or erase the EEPROM.
- Port-open reset: the board reboots every time a tool opens `/dev/ttyUSB0`, then runs `startup` again.
- Library unmaintained since Feb 2014; function size limited by `STRVALSIZE` (120) in `bitlash.h`; max 256 registered C functions.
- Peripherals (OLED, TFT, 7-seg) must be wrapped as C++ functions registered with `addBitlashFunction`.

## 6. Not yet tested

- A user function wrapping a peripheral (SSD1306 OLED over I2C, TM1637 7-segment).
- Functions stored on an SD card.
- Decision: keep Bitlash, or use Arduino C++ plus a command parser (SerialCommands, SimpleCLI, CmdMessenger).
