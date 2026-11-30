# Bus Pirate v3.6 — what it does and a command cheat-sheet

Hardware: Bus Pirate v3.6 (PIC24FJ64GA002 + FT232R USB serial, `/dev/ttyUSB0`). Firmware **v6.1 r1676**, bootloader v4.4, kept on purpose (the newer community releases have no confirmed v3 build; see the notes at the end).

Status key: **tested** = run on this unit during the 2026-11-28 I2C work; **docs** = from the Bus Pirate v3 documentation and my knowledge of the firmware, **not run here**.

## 1. What it is

A USB "serial terminal for buses". You type protocol commands in a terminal and it speaks the protocol on the pins: you see the bytes that came back. Use it to explore and debug unknown chips before writing code, not as a fast programmer.

| Mode (menu `m`) | What for | Status |
|---|---|---|
| 1 HiZ | all pins high impedance, safe idle | tested (idle state after `#`) |
| 2 1-WIRE | DS18B20, iButton, DS2401 | docs |
| 3 UART | talk to a serial device, bridge, sniff | docs |
| **4 I2C** | scan, read IDs, read/write registers, sniff | **tested** (HDC1080 at 0x40) |
| 5 SPI | flash chips (read JEDEC ID), displays, SD cards | docs |
| 6 2WIRE | SLE4442 smart cards, some EEPROMs | docs |
| 7 3WIRE | 93Cxx Microwire EEPROMs | docs |
| 8 LCD | HD44780 parallel LCD helper | docs |

Extras that work in any mode: power supplies (3.3 V, 5 V), switchable pull-ups to Vpu, voltmeter on the ADC pin, frequency counter and PWM/servo output on AUX, an AUX pin you can drive or read.

Binary/script mode also lets other tools drive it (`avrdude -c buspirate`, `flashrom -p buspirate_spi`, OpenOCD): **docs, untested here**. For AVR ISP you already have the USBasp, which is faster.

## 2. The 10-pin header and probe cable (pin names tested; cable colours are the firmware's legend, not checked on the physical cable)

Colours below are what the `v` command prints for pins 1 to 10 (brown ... black). One web source lists the reverse scheme (black = GND, brown = MISO) and another notes that cable colours differ between Bus Pirate versions, so **check wire 1 on your own cable** before trusting a colour. A printable real-size label is in `labels/` (see README).

| Cable colour | Pin | Notes |
|---|---|---|
| brown | GND | |
| red | 3.3 V | from `W` |
| orange | 5 V | from `W` |
| yellow | ADC | voltmeter input (`d`/`D`) |
| green | **Vpu** | pull-up supply, **you must wire it** (3V3→Vpu) for `P` to do anything |
| blue | AUX | general I/O, frequency in, PWM out |
| purple | CLK / SCL | |
| grey | MOSI / SDA / TX | I2C data is the MOSI pin; UART TX out of the Bus Pirate |
| white | CS | |
| black | MISO / RX | UART RX into the Bus Pirate |

(Mode-specific names for the last four pins are shown by the `v` command.) The I/O pins are 5 V tolerant. `W` switches **both** the 3.3 V and 5 V rails on, so wire only the one the target needs. Pull-ups are about 10 kΩ to Vpu (docs).

## 3. Using it

```
picocom -b 115200 /dev/ttyUSB0      (your own terminal; exit with Ctrl-A Ctrl-X)
```

Only from a terminal you are watching: never `picocom`/`minicom` from an unattended script. For scripts use `pyserial` (115200 8N1, newline-terminated commands, read until the `>` prompt), as `pirate-i2c-probe` does: see [I2C-Probe.md](I2C-Probe.md).

First-time order: `m` (pick mode and speed) → `W` (power) → `P` (pull-ups) → scan or commands. Finish with `w` (power off) and `#` (reset, back to `HiZ>`).

## 4. System commands (any mode)

| Cmd | Does | Status |
|---|---|---|
| `?` | help / command list | docs |
| `i` | version, firmware, bootloader | tested |
| `m` | choose mode (then answer the speed/option prompts) | tested |
| `#` | reset the Bus Pirate (about 1 s, prints the banner) | tested |
| `W` / `w` | power supplies on / off | tested |
| `P` / `p` | pull-ups on / off (needs Vpu wired) | tested (`P`) |
| `v` | pin voltages and states (one shot), `V` continuous | tested |
| `d` / `D` | read ADC pin once / continuously (about 0 to 6 V) | docs |
| `a` / `A` / `@` | AUX low / high / read | docs |
| `f` | measure frequency on AUX | docs |
| `g` / `G` | PWM output on AUX: setup / disable | docs |
| `S` | servo pulse output | docs |
| `o` | output display format (HEX, DEC, BIN, RAW) | docs |
| `l` / `L` | bit order MSB-first / LSB-first | docs |
| `=` / `|` | convert a number between bases / reverse its bits | docs |
| `(0)` | list the macros of the current mode, `(n)` runs one | tested (`(1)`) |
| `~` | self-test: **disconnect the target first** (needs its own jumper wiring) | docs |
| `$` | jump to the bootloader (firmware update): **do not type this** | docs |

## 5. Bus syntax (the part between brackets)

| Token | Meaning | Status |
|---|---|---|
| `[` / `]` | START / STOP (or CS low / high in SPI) | tested |
| `{` / `}` | alternate START / STOP | docs |
| `0x41`, `65`, `0b01000001` | write a byte (hex, decimal, binary) | tested (hex) |
| `"text"` | write ASCII bytes | docs |
| `r` or `r:N` | read one byte / N bytes | tested |
| `&` / `%` | delay 1 µs / 1 ms; repeat with `&:10` | docs |
| `:N` after a value | repeat that item N times, e.g. `0xFF:4` | docs |
| `/` `\` `^` | CLK high, low, one tick | docs |
| `-` `_` `.` | DAT high, low, read | docs |

Gotcha (tested): in a mode, a bare number you type is **sent on the bus as a data byte**. A stray digit once clocked a `0x02` out in I2C.

## 6. Quick sheets per mode

### I2C (tested)

```
m 4 3                 mode I2C, speed 3 = ~100 kHz (1=5, 2=50, 3=100, 4=400 kHz)
W  P                  power on, pull-ups on
(1)                   address scan: "0x80(0x40 W) 0x81(0x40 R)" = 7-bit address 0x40
[0x80 0xFE [0x81 r:2]       read 2 bytes of register 0xFE of device 0x40  (write, repeated start, read)
[0x80 0x00]                 write only the register pointer
[0x81 r:4]                  read 4 bytes (no register write)
[0x80 0x02 0x10 0x00]       write register 0x02 = 0x1000 (a config change: check the datasheet first)
```

8-bit address = 7-bit × 2, +1 for reads (0x40 → write 0x80, read 0x81). Read output shows `WRITE: 0x80 ACK`; a NACK there means no device or wrong register. `(2)` is the I2C sniffer macro (docs). Offline helper: `pirate-i2c-probe` does the scan and identifies chips by ID register.

### SPI (docs, untested)

```
m 5                   answer the prompts: speed, clock polarity, clock edge, sample point, CS, output type
W
[0x9F r:3]            read a flash chip's JEDEC ID (manufacturer, type, capacity); [ and ] drive CS
```

Wire CLK, MOSI→DI, MISO←DO, CS, and the chip's WP/HOLD high. Use 3.3 V chips only unless the data sheet says 5 V.

### UART (docs, untested)

```
m 3                   pick baud, data bits, parity, stop bits, idle level, output type
W
(1)                   transparent bridge to the device (reset the Bus Pirate to leave)
(2)                   live monitor
"AT" 0x0D 0x0A  r:20  send text, then read 20 bytes
```

Bus Pirate TX is the **MOSI** pin (to the device's RX), RX is the **MISO** pin (from the device's TX); share GND. Level is 3.3 V or 5 V as set by Vpu/output type: check the target.

### 1-Wire (docs, untested)

```
m 2
[0x33 r:8]            READ ROM of a single device (family byte first; DS18B20 = 0x28)
```

Needs a 4.7 kΩ pull-up on the data pin: the Bus Pirate `P` pull-ups (10 kΩ) usually work for short wires.

## 7. Safety and limits

- Match the voltage: `W` powers the 3.3 V and 5 V pins together; power a 3.3 V sensor from the 3.3 V pin and keep Vpu at 3.3 V. The onboard supplies are small (about 150 mA, docs); do not power motors or LED strips from them.
- Never run `$` or `~` by accident: `$` starts the bootloader, `~` expects its own test wiring.
- Flashing the Bus Pirate firmware is a hardware-risk action: ask first. Not needed: the unit works on v6.1.
- `pirate-i2c-probe` (and `serial-capture`) own the port while they run: do not open a terminal on `/dev/ttyUSB0` at the same time.

## 8. Notes

- Firmware: the community project has newer releases (v7.0, v8.0-rc2, checked 2026-11-28), but v7.0 notes mention "build issues for BPv3" and no v3 binaries were found. The current Bus Pirate docs cover only the 5 and 6, with a separate "v3 unbrick" tool for bricked units. Decision: stay on 6.1.
- The banner says "Bus Pirate v3.5" even on a v3.6 board: that is the firmware family string, not a mismatch.
