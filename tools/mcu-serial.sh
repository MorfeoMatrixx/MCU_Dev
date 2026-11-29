#!/usr/bin/env bash
# Pick a serial port + baud, then open picocom.  Exit picocom with Ctrl-A Ctrl-X.

# Colours only on a terminal (and honour NO_COLOR), so piped output stays plain.
if [[ -t 1 && -z ${NO_COLOR:-} ]]; then
    B=$'\e[1m' D=$'\e[2m' C=$'\e[36m' Y=$'\e[33m' N=$'\e[0m'
else
    B= D= C= Y= N=
fi

banner() {
    local t=' MCU Serial Console '
    local s=' Pick a USB serial port + baud, then open picocom (exit: Ctrl-A Ctrl-X) '
    local w=$(( ${#s} > ${#t} ? ${#s} : ${#t} )) line
    printf -v line '%*s' "$w" ''; line=${line// /═}
    printf '%s╔%s╗\n' "$C" "$line"
    printf '║%s%s%-*s%s%s║\n' "$B" "$N$B" "$w" "$t" "$N" "$C"
    printf '║%s%-*s%s%s║\n' "$N$D" "$w" "$s" "$N" "$C"
    printf '╚%s╝%s\n\n' "$line" "$N"
}
banner

command -v picocom >/dev/null || { echo "picocom not installed"; read -rp "Enter to close "; exit 1; }
shopt -s nullglob
ports=(/dev/ttyUSB* /dev/ttyACM*)
if [[ ${#ports[@]} -eq 0 ]]; then
    echo "No /dev/ttyUSB* or /dev/ttyACM* found — plug in a board."; read -rp "Enter to close "; exit 1
elif [[ ${#ports[@]} -eq 1 ]]; then
    port="${ports[0]}"
else
    echo "Serial ports:"; select port in "${ports[@]}"; do [[ -n $port ]] && break; done
fi
read -rp "Baud [115200]: " baud
exec picocom -b "${baud:-115200}" "$port"
