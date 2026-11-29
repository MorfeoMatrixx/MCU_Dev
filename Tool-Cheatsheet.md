# Tool cheat-sheet

All tools are command-line, live in `~/bin` or `/usr/bin`, and need no GUI. Placeholders in `<angle brackets>`. **Status** says whether the command was actually exercised on the laptop (2026-10-31 and 2026-11-01); "not yet" means copied from the tool's documented usage — check `--help` if it errors.

| Tool | Command | Status |
|---|---|---|
| arduino-cli | `arduino-cli board list` (attached boards) | tested (lists the Pro Micro's port; board shows as "Unknown" in bootloader state) |
| | `arduino-cli core list` / `core search <name>` / `board listall <name>` | tested |
| | `arduino-cli compile -b <fqbn> <sketch_dir>` | tested (ATtiny85/84) |
| | `arduino-cli upload -p <port> -b <fqbn> <sketch_dir>` (serial boards) | tested (Arduino Pro Micro, `arduino:avr:leonardo`, 2026-11-01) — see [Arduino-Pro-Micro.md](Arduino-Pro-Micro.md) |
| | `arduino-cli compile -b <fqbn> -P usbasp --upload <sketch_dir>` (ISP) | tested (ATtiny85) |
| | `arduino-cli board details -b <fqbn> --list-programmers` | tested |
| avrdude | `avrdude -c usbasp -p t85 -B 125kHz` (read signature) | tested |
| | `avrdude -c usbasp -p t85 -B 125kHz -U lfuse:r:-:h -U hfuse:r:-:h -U efuse:r:-:h` (read fuses) | tested |
| | `avrdude -c usbasp -p t85 -B 125kHz -U flash:w:<file.hex>:i` (flash + verify) | tested |
| esptool | `esptool flash-id` | installed (v5.6.0), no board yet |
| | `esptool write-flash 0x0 <firmware.bin>` | not yet |
| dfu-util | `dfu-util -l` (list DFU devices) | runs (none attached) |
| | `dfu-util -a 2 -d 1EAF:0003 -D <fw.bin> -R` (Maple Mini) | not yet |
| st-flash (stlink-tools) | `st-info --probe`, `st-flash write <fw.bin> 0x08000000` | installed, not yet |
| openocd | `openocd -f interface/stlink.cfg -f target/stm32f1x.cfg` | installed, not yet |
| teensy_loader_cli | `teensy_loader_cli --mcu=mk20dx256 -w <fw.hex>` | installed, not yet — see [Teensy.md](Teensy.md) |
| mpremote | `mpremote` (REPL on first device), `mpremote cp main.py :`, `mpremote connect list` | installed (1.29.0), no board yet |
| PlatformIO | `pio device list`, `pio run`, `pio run -t upload`, `pio device monitor` | installed (6.2.0), no project yet |
| serial-capture | `serial-capture /dev/ttyUSB0 -b 115200 -t 5 [--reset] [-s "text"]` | tested (read the Pro Micro's heartbeat on `/dev/ttyACM0`; `--reset`/`-s` not yet) |
| picocom / minicom | interactive; use via the menu entries — [Serial-and-REPL.md](Serial-and-REPL.md) | installed |
| mcu-verify.sh | `~/Linux_RPi/EE_Apps_Installation/mcu-verify.sh` — health check of everything above | tested |

Ports: `/dev/ttyUSB*` (CH340/CP210x/FTDI), `/dev/ttyACM*` (native USB CDC). If "permission denied": group lag — see [Serial-and-REPL.md](Serial-and-REPL.md).
