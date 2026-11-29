# HDC1080 temperature/humidity sensor (I2C) with a Bus Pirate v3.6 — reference

Tested on the laptop, **2026-11-28**, with a Bus Pirate v3.6 (FT232R, `0403:6001`, `/dev/ttyUSB0`, firmware v6.1 r1676) and an **unknown I2C sensor board that turned out to be a TI HDC1080** (the board is not marked; identified from its ID registers). Everything below marked **tested** was run against that board. The Bus Pirate is used for exploration only; no sketch was flashed.

## 1. Quick start

The sensor is at 7-bit address **0x40** (Bus Pirate shows it as write `0x80` / read `0x81`).

```
m  4  3        mode menu → I2C → ~100 kHz
W              power supplies ON (3.3 V and 5 V pins)
P              onboard pull-ups ON
(1)            address scan  → "0x80(0x40 W) 0x81(0x40 R)"
```

Read temperature and humidity in one go (default config, sequential mode):

```
[0x80 0x00]              trigger a conversion (pointer = 0x00)
(wait ~20 ms)
[0x81 r:4]               T high, T low, RH high, RH low
```

`T (°C) = raw16 / 65536 × 165 − 40` and `RH (%) = raw16 / 65536 × 100`.

Drive it non-interactively with a short pyserial script (115200 8N1, newline-terminated commands, 0.3–1 s wait per command). Do **not** use picocom/minicom unattended; `serial-capture` only sends one string, so it cannot run this sequence. Finish with `w` (power off) and `#` (reset to `HiZ>`).

## 2. Wiring (Bus Pirate 10-pin header → sensor)

Header silkscreen: GND, 3V3, 5V, ADC, **Vpu**, AUX, CLK, MOSI, CS, MISO.

| Bus Pirate pin | Sensor pin | Note |
|---|---|---|
| MOSI | SDA | in I2C mode MOSI is the data line |
| CLK | SCL | |
| GND | GND | |
| 3V3 | VCC | HDC1080 runs from 2.7–5.5 V |
| 3V3 | **Vpu** | jumper *wire* between two header pins, not a solder jumper |

CS, MISO, AUX and ADC stay unconnected. The solder jumpers on the board (Vreg, USB power) are unrelated; leave them alone.

## 3. Pull-ups and Vpu

- The onboard 10 kΩ pull-ups (`P`) are fed from the **Vpu pin**, which `W` does not power. With nothing on Vpu they have no voltage to pull to.
- Many breakout boards carry their own pull-ups to VCC, so the bus can still work without the Vpu wire. This one did: **Vpu read only 2.28–2.39 V** (`v` command) while 3V3 was 3.33 V, i.e. the 3V3→Vpu wire was not making contact.
- 2.3 V is just under the sensor's logic-high threshold (about 0.7 × VDD = 2.34 V), so the bus was marginal. It did not corrupt anything at 100 kHz with short leads. Reseat the wire (or add the Vpu→3V3 link) before trying 400 kHz or longer leads.
- A low Vpu cannot make readings less *precise*: the sensor digitizes internally. It can only cause NACKs or wrong bytes.

## 4. Identifying an unknown I2C device (tested workflow)

1. `(1)` scan → one device at 0x40.
2. Read the 16-bit ID registers (big-endian):

| Probe | Reply | Meaning |
|---|---|---|
| `[0x80 0xFE [0x81 r:2]` | `0x5449` | ASCII "TI", Texas Instruments |
| `[0x80 0xFF [0x81 r:2]` | `0x1050` | HDC1080 (an INA226 also answers `0x5449` at `0xFE`, but its `0xFF` is `0x2260`) |

3. Probes written for other chips on the same address simply NACK or return `0xFF`: `0xE7` user register (HTU21/Si7021) NACKed, the INA219 config read returned `0xFFFF`. These are harmless; none wrote a config register.

Other chips that answer at 0x40: HTU21D / SHT21 / Si7021, INA219, PCA9685, TMP006.

## 5. HDC1080 register map (from the datasheet, config read **tested**)

| Reg | Content | Note |
|---|---|---|
| 0x00 | temperature | reading it, or writing just the pointer, triggers a conversion |
| 0x01 | humidity | |
| 0x02 | configuration | read back `0x1000` (default: sequential T+RH mode, 14-bit, heater off) |
| 0xFB–0xFD | serial ID | |
| 0xFE / 0xFF | manufacturer / device ID | `0x5449` / `0x1050` |

Writing the config register (resolution, heater, battery status) is **untested**; the heater and mode bits change behaviour, so check before writing.

## 6. Results (tested)

- **Single reads:** 3 samples, then 10 samples, all stable: about 20.5 °C, 66.3–66.8 % RH.
- **20-minute log, one sample every 30 s, 41/41 valid, no bus errors:**

| | Mean | Std dev | Min | Max |
|---|---|---|---|---|
| Temperature | 20.60 °C | 0.23 °C | 20.21 °C | 21.08 °C |
| Humidity | 66.37 % | 0.17 % | 65.9 % | 66.7 % |

No drift over the run (the sensor does not warm up from being left powered). Neighbouring samples differ by up to about 0.7 °C, most likely air movement and quantization noise, not bus corruption. The CSV was not kept (written to a scratch folder).

## 7. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Scan finds nothing | no Vpu wire and a bare chip without its own pull-ups; SDA/SCL swapped; sensor unpowered (measure VCC); try a slower speed (menu option 1 or 2) |
| NACK on the pointer write | wrong address, or the sensor is still powering up (wait about 1 s after `W`) |
| Read returns `0xFF 0xFF` | conversion not finished, or the sensor is not selected by the pointer write |
| A stray digit typed into the terminal shows as `WRITE: 0x0N` | in I2C mode, bare numbers are sent on the bus as data bytes; the I2C mode menu has no "output type" prompt on this firmware |
| `v` shows Vpu far below 3V3 | wire missing or loose (see section 3) |
