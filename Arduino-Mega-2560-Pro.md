# Mega 2560 PRO (EGBO, ATmega2560 + CH340, USB-C) — programming reference

Tested on the laptop, **2026-11-02**. Photo: `ATMEGA2560_Pro.png`. USB-C connects to an on-board **CH340** (`1a86:7523`) → `/dev/ttyUSB0`. 16 MHz crystal, 5 V (AMS1117 regulators on board). Fuses were **not** read (no ISP used); clock confirmed only by serial timing (`millis()` advanced 1000 ms per 1 s beat).

## 1. Quick start

```bash
arduino-cli compile -b arduino:avr:mega:cpu=atmega2560 --output-dir <scratch> <sketch_dir>
arduino-cli upload  -b arduino:avr:mega:cpu=atmega2560 -p /dev/ttyUSB0 --input-dir <scratch> <sketch_dir>
serial-capture -b 115200 -t 5 --reset /dev/ttyUSB0
```

- FQBN `arduino:avr:mega:cpu=atmega2560`; stock STK500v2 ("wiring") bootloader, 115200 baud. **Tested.**
- `arduino-cli board list` shows the board only as "Unknown" (the CH340 carries no board identity) — pass `-b` explicitly.

## 2. Auto-reset

The CH340's DTR resets the chip into the bootloader on upload; no button press needed. Opening the serial port also resets the board (startup flashes repeat).

## 3. LEDs

Onboard **L = D13 (PB7 / OC0A)**, active-HIGH. D13 is a hardware PWM pin on the Mega, so `analogWrite()` works directly (no timer-ISR workaround as on the Pro Mini).

- `~/Arduino/mega2560_breathe/mega2560_breathe.ino` — 3 rapid startup flashes, `mega2560 up` on serial (115200), then D13 breathes (3 s period, triangle squared). 3590 B flash / 192 B RAM.
- `~/Arduino/mega2560_test/mega2560_test.ino` — first upload test: startup flashes plus a 100 ms heartbeat and `beat N t=ms` each second.

## 4. Status

**Tested 2026-11-02:** compile, upload, serial output (`mega2560 up`, then `beat` every 1000 ms). LED startup flashes and heartbeat **confirmed by the owner** (2026-11-02). `mega2560_breathe`: upload, `mega2560 up` serial line, 3 flashes and breathing **confirmed by the owner** (2026-11-02). Signature/fuses via ISP (ICSP header) **not tested**.
