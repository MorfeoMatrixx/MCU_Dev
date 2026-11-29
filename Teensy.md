# Teensy 2.0 / 3.x

Status: core and loader installed; **not yet used** (commands below follow PJRC's documented usage — verify with `teensy_loader_cli --help` on first use).

## Building
Teensy support comes from the PJRC board index via arduino-cli/IDE 2 (no separate Teensyduino installer): core `teensy:avr` (1.62.0 installed). Find the board: `arduino-cli board listall teensy`.

## Flashing headless: teensy_loader_cli
```bash
teensy_loader_cli --mcu=<mcu> -w -v <firmware.hex>     # -w waits for the bootloader (press the Teensy's button)
```
| Board | `--mcu` |
|---|---|
| Teensy 2.0 | `atmega32u4` |
| Teensy 3.0 | `mk20dx128` |
| Teensy 3.1 / 3.2 | `mk20dx256` |
| Teensy LC | `mkl26z64` |

`teensy_loader_cli` comes from apt, or is built from PJRC's source into `~/bin` if the package is missing. The udev rule `49-teensy.rules` (PJRC) is installed with the Teensy option — without it the loader needs `sudo`. As with all udev changes, reboot after installation.
