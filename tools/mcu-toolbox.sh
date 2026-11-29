#!/usr/bin/env bash
# Shell with a cheat-sheet for the installed MCU tools.  mcu-toolbox [tool|flash]
export PATH="$HOME/bin:$HOME/.local/bin:$PATH"
want="${1:-all}"
show() {   # show TOOL "usage line"...
    local t="$1"; shift
    command -v "$t" >/dev/null 2>&1 || return 0
    [[ $want == all || $want == "$t" || ( $want == flash && $t =~ ^(avrdude|esptool|dfu-util|st-flash|openocd|teensy_loader_cli)$ ) ]] || return 0
    printf '\n\033[1m%s\033[0m\n' "$t"; printf '  %s\n' "$@"
}
printf '\033[1mMCU toolbox\033[0m  (type "exit" to close)   verify: ~/Linux_RPi/EE_Apps_Installation/mcu-verify.sh   docs: ~/Electronics/MCU_DEV/\n'
show arduino-cli 'arduino-cli board list' 'arduino-cli compile -b <fqbn> <sketch>' 'arduino-cli upload -p <port> -b <fqbn> <sketch>' 'arduino-cli core list'
show pio         'pio device list' 'pio run' 'pio run -t upload' 'pio device monitor'
show avrdude     'avrdude -c usbasp -p t85 -B 125kHz -U flash:w:<file.hex>:i   # -B 125kHz: needed for factory 1 MHz chips (ISP clock must be < chip clock / 4)'
show esptool     'esptool flash-id' 'esptool write-flash 0x0 <firmware.bin>'
show dfu-util    'dfu-util -l' 'dfu-util -a 2 -d 1EAF:0003 -D <fw.bin> -R   # Maple Mini'
show st-flash    'st-flash write <fw.bin> 0x08000000'
show openocd     'openocd -f interface/stlink.cfg -f target/stm32f1x.cfg'
show teensy_loader_cli 'teensy_loader_cli --mcu=TEENSY31 -w <fw.hex>'
show mpremote    'mpremote            # REPL on first device' 'mpremote cp main.py :'
show serial-capture 'serial-capture /dev/ttyUSB0 -b 115200 -t 5'
echo
exec "${SHELL:-bash}"
