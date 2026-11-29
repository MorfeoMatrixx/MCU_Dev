#!/usr/bin/env bash
# mcu-led-tune: tune an RGB colour by eye. Sweeps one channel in small steps, sending each value
# over serial to a board running ~/Arduino/led_tune/led_tune.ino ("R G B" per line), pausing at
# every step. Press any key when the LED looks right: that value is printed and kept on the LED.
# With no keypress the sweep repeats forever.
#
# Default: yellow tuning (R=255, B=0, sweep G 0..120 in steps of 5, 1.2 s per step).
set -u

PORT=/dev/ttyUSB0
BAUD=9600
CH=g             # channel to sweep: r | g | b
R=255 G=0 B=0    # the other channels keep these values
START=0 END=120 STEP=5
DELAY=1.2

usage() {
  cat <<EOF
Usage: ${0##*/} [options]
  -p PORT    serial port             (default $PORT)
  -c CH      channel to sweep r|g|b  (default $CH)
  -r/-g/-b N fixed value of the other channels 0-255 (default R=$R G=$G B=$B)
  -s N       first value             (default $START)
  -e N       last value              (default $END)
  -i N       increment               (default $STEP)
  -d SEC     pause per step          (default $DELAY)
Press any key to select the value being shown; Ctrl-C aborts and turns the LED off.
EOF
}

while getopts "p:c:r:g:b:s:e:i:d:h" o; do
  case $o in
    p) PORT=$OPTARG ;; c) CH=$OPTARG ;;
    r) R=$OPTARG ;; g) G=$OPTARG ;; b) B=$OPTARG ;;
    s) START=$OPTARG ;; e) END=$OPTARG ;; i) STEP=$OPTARG ;; d) DELAY=$OPTARG ;;
    h) usage; exit 0 ;; *) usage >&2; exit 2 ;;
  esac
done
case $CH in r|g|b) ;; *) echo "channel must be r, g or b" >&2; exit 2 ;; esac
[[ $STEP -ge 1 ]] || { echo "increment must be >= 1" >&2; exit 2; }
[[ -t 0 ]] || { echo "needs an interactive terminal (key press selects the value)" >&2; exit 2; }
[[ -c $PORT ]] || { echo "no such port: $PORT" >&2; exit 1; }

if holder=$(fuser "$PORT" 2>/dev/null) && [[ -n $holder ]]; then
  echo "$PORT is in use by PID(s):$holder (close picocom/minicom/etc. first)" >&2
  exit 1
fi

stty -F "$PORT" "$BAUD" raw -echo -hupcl || exit 1
exec 3<>"$PORT" || exit 1

selected=0
cleanup() {
  [[ $selected -eq 1 ]] || printf '0 0 0\n' >&3 2>/dev/null   # abort: LED off
  exec 3>&- 3<&-
}
trap cleanup EXIT
trap 'exit 130' INT TERM

send() {   # send R G B, show the board's reply
  local reply=
  printf '%d %d %d\n' "$1" "$2" "$3" >&3
  read -r -t 0.5 reply <&3 || true
  printf '%s' "${reply%$'\r'}"
}

sleep 1.5                                     # let the board settle after the port opens
read -r -t 0.3 _junk <&3 || true              # drop any boot banner
echo "Sweeping $CH from $START to $END step $STEP (others: R=$R G=$G B=$B). Press any key to pick."

pass=0
while true; do
  pass=$((pass + 1))
  for ((v = START; v <= END; v += STEP)); do
    r=$R g=$G b=$B
    case $CH in r) r=$v ;; g) g=$v ;; b) b=$v ;; esac
    ack=$(send "$r" "$g" "$b")
    printf '\rpass %-3d  %s=%-3d   (R=%-3d G=%-3d B=%-3d)  board: %-14s' "$pass" "$CH" "$v" "$r" "$g" "$b" "$ack"
    if read -rsn1 -t "$DELAY" _key </dev/tty; then
      selected=1
      printf '\n\nSelected: R=%d G=%d B=%d   (LED left on this colour)\n' "$r" "$g" "$b"
      printf 'Use: setLed(%d, %d, %d);\n' "$r" "$g" "$b"
      exit 0
    fi
  done
done
