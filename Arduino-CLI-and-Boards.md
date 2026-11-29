# arduino-cli, board packages and cores

## Where things live
| What | Where |
|---|---|
| arduino-cli binary | `~/bin/arduino-cli` (v1.5.1 on the laptop) |
| CLI config | `~/.arduino15/arduino-cli.yaml` |
| Arduino IDE 2 config (separate!) | `~/.arduinoIDE/arduino-cli.yaml` — created at the IDE's first launch |
| Installed cores / tools | `~/.arduino15/packages/` (shared by the CLI and IDE 2) |
| Sketchbook (your sketches, hand-installed cores) | `~/Arduino` |

The CLI and IDE 2 share installed cores but have **separate board-URL lists**; keep them the same (compare with `arduino-cli config get board_manager.additional_urls` and `arduino-cli --config-file ~/.arduinoIDE/arduino-cli.yaml config get board_manager.additional_urls`).

## Board index URLs
| Core | URL | Core ID |
|---|---|---|
| Arduino AVR | built in | `arduino:avr` |
| ESP32 | `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json` | `esp32:esp32` |
| ESP8266 | `https://arduino.esp8266.com/stable/package_esp8266com_index.json` | `esp8266:esp8266` |
| STM32duino | `https://github.com/stm32duino/BoardManagerFiles/raw/main/package_stmicroelectronics_index.json` | `STMicroelectronics:stm32` |
| ATTinyCore | `http://drazzy.com/package_drazzy.com_index.json` | `ATTinyCore:avr` |
| MicroCore (ATtiny13) | `https://mcudude.github.io/MicroCore/package_MCUdude_MicroCore_index.json` | `MicroCore:avr` |
| Teensy | `https://www.pjrc.com/teensy/package_teensy_index.json` | `teensy:avr` |

Installed on the laptop (2026-10-31): arduino:avr 1.8.8, esp32 3.3.12, esp8266 3.1.2, STM32 3.0.0, MicroCore 2.5.2, teensy 1.62.0, ATTinyCore 1.5.2.

## Everyday commands
```bash
arduino-cli config add board_manager.additional_urls <URL>
arduino-cli core update-index
arduino-cli core search <name>          # find a core
arduino-cli core install <core-id>
arduino-cli core list                   # installed cores + available updates
arduino-cli board listall <text>        # find an FQBN
arduino-cli board list                  # attached boards
arduino-cli compile -b <fqbn> <sketch_dir>
arduino-cli upload  -b <fqbn> -p <port> <sketch_dir>
arduino-cli board details -b <fqbn>     # menu options (clock, chip, …) and programmers
```

**Tested FQBNs:** `ATTinyCore:avr:attinyx5:chip=85,clock=8internal` (ATtiny85, ISP via USBasp — [doc](ATtiny85-USBasp-Programming.md)) · `arduino:avr:leonardo` (Arduino Pro Micro 5 V/16 MHz, USB bootloader — [doc](Arduino-Pro-Micro.md)).

**FQBN with menu options:** `package:arch:board:opt1=val1,opt2=val2`, e.g. `ATTinyCore:avr:attinyx5:chip=85,clock=8internal`. Find the option names with `board details`.

## Pitfalls
- **One dead index URL breaks every command** ("Error initializing instance"). Remove it: `arduino-cli config remove board_manager.additional_urls <URL>` (this happened with the ATTinyCore URL 2026-10-20 → 10-30, an expired TLS certificate).
- A core installed by hand in `~/Arduino/hardware/<name>` **shadows** the same core from the index (it then won't show in `core search`/`core install`). Delete the hand copy once the index works.
- For ISP chips (ATtiny) the clock a sketch is built for must match the chip's current fuses — see [ATtiny85-USBasp-Programming.md](ATtiny85-USBasp-Programming.md).
- Install/repair of the toolchain itself: `~/Linux_RPi/EE_Apps_Installation/README.md`.
