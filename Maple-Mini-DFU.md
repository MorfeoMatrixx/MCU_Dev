# Maple Mini (STM32F103, DFU bootloader)

Status: **not yet used** — notes carried over from the install docs. The Maple core is legacy and unmaintained; that is expected, not a bug.

## Building (laptop only, GUI)
The laptop installer can side-install **Arduino IDE 1.8.19** (separate folder and menu entry from IDE 2) and clone the legacy `Arduino_STM32` core into `~/Arduino_1.8.19_sketchbook/hardware/`, because the Maple core isn't distributed as a modern Boards Manager package. In IDE 1.8.19 set *File → Preferences → Sketchbook location* to `~/Arduino_1.8.19_sketchbook`, restart, and the Maple boards appear under *Tools → Board*. There is deliberately no headless (CLI) Maple build.

(The uConsole has no Maple core: build the `.bin` on the laptop, carry it over by NAS/USB, flash with `dfu-util`.)

## Flashing with dfu-util
```bash
dfu-util -l                                            # should list 1eaf:0003 in bootloader mode
dfu-util -a 2 -d 1EAF:0003 -D your_firmware.bin -R     # flash and reset
```
`-a 2` and `1EAF:0003` are the standard Maple DFU bootloader identity. The board must be in bootloader mode: usually a double-tap on reset or the BOOT jumper, depending on your Mini's revision. `/etc/udev/rules.d/40-mcu-dev.rules` gives the `plugdev` group access to the bootloader (`1eaf:0003`) and serial (`1eaf:0004`) devices.
