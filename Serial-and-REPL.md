# Serial ports, monitors and MicroPython REPL

Status: tools installed and found by `mcu-verify.sh`. **`serial-capture` tested** with an Arduino Pro Micro on `/dev/ttyACM0` (2026-11-01, [Arduino-Pro-Micro.md](Arduino-Pro-Micro.md)); picocom/minicom/`mcu-serial` and mpremote not yet tested.

## Ports and permissions
- `/dev/ttyUSB*` = USB-serial chips (CH340, CP210x, FTDI); `/dev/ttyACM*` = native USB CDC boards.
- Access needs the `dialout` group (serial) and `plugdev` (generic USB, DFU). After the installer adds them, **reboot** — on KDE a plain log out/in can leave stale groups (details: `~/Linux_RPi/EE_Apps_Installation/docs/INSTALL-NOTES.md`). `mcu-verify.sh` reports `[!!]` when a group is configured but not active.
- Stopgap without re-login: `sg dialout -c "<command>"`.
- `/etc/udev/rules.d/40-mcu-dev.rules` tells **ModemManager to ignore** common MCU USB vendors (otherwise "port busy"/slow uploads). Check what grabbed a port: `fuser -v /dev/ttyUSB0`.
- No `/dev/ttyUSB*` at all with a CH340 clone? `brltty` (braille daemon) may have taken it — remove it (`sudo apt remove brltty`) and replug.

## Reading output without a terminal (scripts / Claude Code)
```bash
serial-capture /dev/ttyUSB0 -b 115200 -t 5            # print 5 s of output, then exit
serial-capture /dev/ttyUSB0 -b 115200 -t 5 --reset    # pulse DTR first (resets many boards)
serial-capture /dev/ttyUSB0 -t 3 -s "help"            # send a line, then read
```
`serial-capture` is a small pyserial script in `~/bin` — it never needs a TTY, unlike picocom/minicom, which hang when run unattended.

## Interactive monitors (menu entries or terminal)
- **Serial Monitor (picocom)** menu entry = `~/bin/mcu-serial`: lists ports, asks baud (default 115200), opens picocom. Exit: **Ctrl-A Ctrl-X**.
- `picocom -b 115200 /dev/ttyUSB0` directly; `minicom -s` for its setup menu (exit: Ctrl-A X).
- PlatformIO: `pio device list`, `pio device monitor -b 115200`.

## MicroPython (Pico, ESP32, ESP8266)
```bash
mpremote                      # REPL on the first device found (exit: Ctrl-X)
mpremote connect list         # list devices
mpremote cp main.py :         # copy a file to the board
mpremote run script.py        # run a local script on the board
```
Thonny (laptop only) is the GUI alternative; `mpremote` is the scriptable one.
