# Arduino Pro Mini (ATmega328P, 5 V / 16 MHz) — programming reference

Tested on the laptop, **2026-11-01**, via an **FT232 USB-serial adapter** (`0403:6001`, `/dev/ttyUSB0`). The Pro Mini has no USB; the adapter is all the laptop sees. Variant **5 V / 16 MHz as stated by the owner** (fuses not readable through the bootloader, so the clock is assumed, not measured).

## 1. Quick start

```bash
arduino-cli compile -b arduino:avr:pro:cpu=16MHzatmega328 --output-dir <scratch> <sketch_dir>
arduino-cli upload  -b arduino:avr:pro:cpu=16MHzatmega328 -p /dev/ttyUSB0 --input-dir <scratch> <sketch_dir>
```

- FQBN `arduino:avr:pro:cpu=16MHzatmega328` (3.3 V / 8 MHz boards use `cpu=8MHzatmega328`). Upload speed 57600 baud (Optiboot/STK500v1).
- **Signature check (read-only):** `avrdude -v -p m328p -c arduino -P /dev/ttyUSB0 -b 57600 -n` → `0x1e950f` (ATmega328P). **Tested.**

## 2. Wiring (adapter → Pro Mini 6-pin header)

| Adapter | Pro Mini |
|---|---|
| TXD | RXI |
| RXD | TXO |
| DTR | DTR (auto-reset) |
| VCC (5 V jumper) / GND | VCC / GND |

## 3. Auto-reset

Works through the adapter's DTR line, no button press needed. (Early failures with `stk500_getsync(): not in sync: resp=0x00` and a silent board were a **wiring error**, since fixed. If you see that symptom again, check the DTR, TX/RX and power wiring first.)

## 4. LEDs

Only **D13 (PB5)** is a user LED, active-HIGH. D13 is not a PWM pin, so `promini_breathe` makes it breathe with a Timer1 interrupt PWM (62.5 kHz tick, 7-bit counter, ~488 Hz, `BREATH_MS` 3000). Sketch: `~/Arduino/promini_breathe/promini_breathe.ino` (882 B).

**Tested 2026-11-01:** compiles, uploads. Breathing effect **confirmed by the owner** (2026-11-01).
