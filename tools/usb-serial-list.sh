#!/usr/bin/env bash
# List USB serial devices with descriptions (non-interactive, read-only).
#
# Usage: usb-serial-list.sh [-v]
#
# Shows port, VID:PID, a guess at what the chip/board is, and the USB strings.
# -v also shows serial number, USB location and access (dialout group) status.
# Exit status: 0 = at least one device found, 1 = none found.
# Reads /sys directly: no pyserial, no udevadm, no root needed.

verbose=0
case "${1:-}" in
    -v|--verbose) verbose=1 ;;
    "") ;;
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "usage: ${0##*/} [-v]" >&2; exit 2 ;;
esac

# VID:PID -> what it usually is (guesses; the USB chip says nothing about the MCU behind it)
declare -A KNOWN=(
    [1a86:7523]='CH340 USB-serial (clone Nano/Mega/Pro Mini adapters)'
    [1a86:55d4]='CH9102 USB-serial (ESP32 boards)'
    [10c4:ea60]='CP210x USB-serial (ESP32/ESP8266 boards)'
    [0403:6001]='FTDI FT232R USB-serial (Pro Mini adapters, Arduino clones)'
    [0403:6015]='FTDI FT231X USB-serial'
    [2341:0043]='Arduino Uno (ATmega16U2)'
    [2341:0042]='Arduino Mega 2560 (ATmega16U2)'
    [2341:8036]='Arduino Leonardo / Pro Micro-class (ATmega32U4)'
    [1b4f:9206]='SparkFun Pro Micro 5V/16MHz (ATmega32U4, USB CDC)'
    [1b4f:9205]='SparkFun Pro Micro 5V/16MHz (ATmega32U4, bootloader)'
    [2e8a:0005]='Raspberry Pi Pico (MicroPython CDC)'
    [2e8a:000a]='Raspberry Pi Pico (CDC)'
    [303a:1001]='Espressif native USB (ESP32-S2/S3/C3)'
    [0483:5740]='STM32 virtual COM port'
    [16c0:0483]='Teensy USB serial'
    [16d0:087e]='Digispark DigiCDC (ATtiny85 USB serial)'
    [1eaf:0004]='Maple Mini serial'
    [1eaf:0024]='uConsole built-in KEYBOARD (CDC serial): NEVER open, upload to or monitor'
)

# Colours only on a terminal (and honour NO_COLOR), so piped output stays plain.
if [[ -t 1 && -z ${NO_COLOR:-} ]]; then
    B=$'\e[1m' D=$'\e[2m' C=$'\e[36m' G=$'\e[32m' R=$'\e[31m' Y=$'\e[33m' N=$'\e[0m'
else
    B= D= C= G= R= Y= N=
fi

banner() {
    local t=' USB Serial Device Lister '
    local s=' Which board is on which /dev/tty port? (read-only) '
    local w=$(( ${#s} > ${#t} ? ${#s} : ${#t} )) line
    printf -v line '%*s' "$w" ''; line=${line// /═}
    printf '%s╔%s╗\n' "$C" "$line"
    printf '║%s%s%-*s%s%s║\n' "$B" "$N$B" "$w" "$t" "$N" "$C"
    printf '║%s%-*s%s%s║\n' "$N$D" "$w" "$s" "$N" "$C"
    printf '╚%s╝%s\n\n' "$line" "$N"
}

# Double-clicked in a file manager ("Run in Terminal"): the window would close
# before the output can be read. A shell parent means a normal command-line run.
pause_if_launched_from_gui() {
    local parent
    parent=$(cat "/proc/$PPID/comm" 2>/dev/null) || return 0
    if [[ -t 0 ]]; then
        case $parent in
            bash|zsh|fish|sh|dash|claude) ;;
            *) read -rp $'\nPress Enter to close...' _ ;;
        esac
    fi
}

# Read a sysfs attribute, empty if missing.
attr() { [[ -r $1 ]] && tr -d '\n' < "$1"; }

banner
shopt -s nullglob
ports=(/dev/ttyUSB* /dev/ttyACM*)   # USB serial only; sorted by the glob

if ((${#ports[@]} == 0)); then
    echo "${Y}No USB serial devices found.${N} Plug in a board."
    pause_if_launched_from_gui
    exit 1
fi

# Is the dialout group active in *this* shell? (not just listed in /etc/group)
in_dialout=0
dialout_gid=$(getent group dialout | cut -d: -f3)
for g in $(id -G); do [[ $g == "$dialout_gid" ]] && in_dialout=1; done

for dev in "${ports[@]}"; do
    name=${dev##*/}
    # Walk up from the tty node to the USB device directory (the one with idVendor).
    d=$(readlink -f "/sys/class/tty/$name/device" 2>/dev/null)
    while [[ -n $d && $d != / && ! -e $d/idVendor ]]; do d=${d%/*}; done
    [[ -e $d/idVendor ]] || continue

    vp="$(attr "$d/idVendor"):$(attr "$d/idProduct")"
    echo "${G}●${N} ${B}$dev${N}  ${C}[$vp]${N}  ${KNOWN[$vp]:-${Y}unknown VID:PID${N}}"

    strings=$(attr "$d/manufacturer")
    prod=$(attr "$d/product")
    [[ -n $strings && -n $prod ]] && strings+=" / "
    strings+=$prod
    echo "    ${D}USB strings:${N} ${strings:-(none)}"

    if ((verbose)); then
        echo "    ${D}serial:${N} $(attr "$d/serial" | grep . || echo '(none)')   ${D}location:${N} ${d##*/}"
        if [[ -r $dev && -w $dev ]]; then acc="${G}ok${N}"; else acc="${R}NO ACCESS${N}"; fi
        ((in_dialout)) || acc+=" ${Y}(this shell lacks the dialout group; use sg dialout -c)${N}"
        echo "    ${D}access:${N} $acc"
    fi
    echo
done

pause_if_launched_from_gui
