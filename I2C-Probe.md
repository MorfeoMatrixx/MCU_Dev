# pirate-i2c-probe: I2C scan and identify with an offline knowledge base

Tested on the laptop, **2026-11-28**, with a Bus Pirate v3.6 (`/dev/ttyUSB0`, firmware v6.1) and an HDC1080 board at 0x40. Source: `tools/pirate-i2c-probe.py` (command `pirate-i2c-probe`) and its knowledge base `tools/mcu-i2c-devices.txt` (linked beside it in `~/bin`). Needs only `python3` + `pyserial`; no network at run time.

## Usage

```bash
pirate-i2c-probe                    # scan, then identify every address that answers (about 4 s)
pirate-i2c-probe -v                 # also show the candidates that were ruled out, with the bytes read
pirate-i2c-probe lookup 0x76 BME    # offline: look up addresses or names in the KB
pirate-i2c-probe list               # offline: the whole KB
pirate-i2c-probe read 0x40 FE 2     # raw read: write register FE, repeated start, read 2 bytes -> 54 49
```

Options: `--port` (default `/dev/ttyUSB0`), `--speed 5|50|100|400`, `--no-power` (target self-powered), `--no-pullups`, `--allow-risky`.

Wiring is the same as in [HDC1080-BusPirate.md](HDC1080-BusPirate.md): MOSI = SDA, CLK = SCL, GND, VCC from the 3V3 pin, and a wire from 3V3 to Vpu if the sensor board has no pull-ups of its own. Switching the supplies on (`W`) powers **both** the 3V3 and 5V pins, so connect only the one the sensor needs.

Output per address: `CONFIRMED` (the ID register matched), `possible` (address match only: the chip has no ID register, or the read was skipped), `ruled out` (only with `-v`). The script checks that the port really is a Bus Pirate before sending anything, and powers the supplies off and resets the Bus Pirate when it finishes.

## How it identifies

1. The Bus Pirate address scan gives the addresses that ACK.
2. Each address is looked up in the KB (about 100 chips: sensors, IMUs, displays, I/O expanders, RTCs).
3. For candidates with an ID register, it writes only the register pointer, restarts and reads the ID bytes. The same read is shared between candidates.

## Safety rule: output devices

Entries marked `nowrite` (PCF8574 / LCD backpacks, MCP23017, DACs, PWM or LED drivers, HT16K33, I2C muxes, OLEDs) may react to any written byte (relays switch, a mux changes channel). If **any** candidate at an address is `nowrite`, register probes there are skipped (`possible`, with a note) unless you pass `--allow-risky`. Read-only probes (no register byte) always run. Confirm `--allow-risky` with the owner of the hardware before using it on a bus that has relays or a mux.

## Knowledge-base format

One line per chip in `mcu-i2c-devices.txt`, seven fields separated by ` | `: address(es), name, kind, probe, risk, ver, note. The probe is `REG/LEN/EXPECT` (hex; `.` is a wildcard nibble; commas separate alternatives), and the file header documents the rest. The `ver` column says how far to trust an ID value:

| ver | Meaning |
|---|---|
| `hw` | run on hardware here (HDC1080 only) |
| `web` | ID register and value confirmed in vendor datasheet or driver source on 2026-11-28 (BME280, BMP280, BMP180, BMP390, MPU6050/6500/9250, VL53L0X, VL6180X, LSM6DS3/DSOX, LSM9DS1, LIS3MDL, APDS9960, TCS34725, LTR390, MCP9808, MPR121, Si7021, AHT) |
| `mem` | from datasheet knowledge, **not re-verified online**: a mismatch means "check the datasheet", not "wrong chip" |
| `-` | no ID register, address match only (BH1750, SHT3x, SGP30, DS3231, EEPROMs and others) |

Addresses come from the Adafruit I2C_Addresses list and the Tasmota I2C device table. To add a chip, copy a line and edit it; the script rejects malformed lines with the line number.

## Known limits

- **Untested:** every probe except the HDC1080's. The scan, the `-v` output, the raw `read`, the power-off/reset and the NACK handling were run on the one board attached.
- Clones report other IDs (some GY-521 MPU6050 boards read 0x98, a BMP280 sold as BME280 reads 0x58): `ruled out` on a known address usually means a clone, check with `read`.
- Chips with no ID register (INA219, ADS1115) match only their power-on default configuration, so a configured chip will be ruled out.
- Chips that sleep or need a wake-up (AM2320, PAJ7620) or a command plus delay (SHT3x/4x, SGP30, SCD30) are address-only.
- OLED controllers (SSD1306 / SH1106 / SSD1315) cannot be told apart by the scan.
- Bus Pirate only; the KB itself is not tied to it, so the same file can feed an Arduino or ESP scanner later.
