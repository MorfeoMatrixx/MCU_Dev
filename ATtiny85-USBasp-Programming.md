# ATtiny85 programming with a USBasp — reference

Tested end to end on 2026-10-31 (Pop!_OS 24.04 laptop): signature read, flashing, fuse change to 8 MHz, `arduino-cli` upload, and blinking the onboard LED on PB1.

Versions used: arduino-cli 1.5.1 · ATTinyCore 1.5.2 · avrdude 7.1 (system) / 6.3 (bundled with `arduino:avr`, what arduino-cli calls) · USBasp `16c0:05dc`.

---

## 1. Quick start (chip already set to 8 MHz internal)

```bash
arduino-cli compile -b ATTinyCore:avr:attinyx5:chip=85,clock=8internal -P usbasp --upload <sketch_dir>
```

If that fails with **"target does not answer (0x01)"**, the chip is probably still at its factory 1 MHz → see section 4.

---

## 2. Wiring

### ATtiny85 pins (DIP-8)

```
            ┌──────┐
 RESET  PB5 │1    8│ VCC
        PB3 │2    7│ PB2  SCK
        PB4 │3    6│ PB1  MISO   ← onboard LED on many boards
        GND │4    5│ PB0  MOSI
            └──────┘
```

### ISP signals to chip

| Signal | ATtiny85 pin |
|---|---|
| RESET | 1 |
| MOSI | 5 (PB0) |
| MISO | 6 (PB1) |
| SCK | 7 (PB2) |
| VCC | 8 |
| GND | 4 |

### USBasp 10-pin header ↔ standard 6-pin ISP (adapter / cable mapping)

| Signal | 10-pin header | 6-pin ISP |
|---|---|---|
| MOSI | 1 | 4 |
| VCC | 2 | 2 |
| RESET | 5 | 5 |
| SCK | 7 | 3 |
| MISO | 9 | 1 |
| GND | 4, 6, 8, 10 (all tied) | 6 |

(10-pin pin 3 is unused.) Pin 1 on each connector is marked by the arrow/notch; the two connectors are **not** pin-for-pin the same, which is the classic mistake: MISO/MOSI swapped, or an adapter wired to the wrong header orientation. Check against the silkscreen on your adapter.

Power: many USBasp clones only power the target if the **target-power jumper** (JP1 / "5V") is fitted. A target with no VCC gives the same "does not answer" symptom as bad wiring. Mind the 3.3 V / 5 V jumper for 3.3 V targets.

---

## 3. Arduino pin numbers (ATTinyCore)

Arduino pin *n* = port bit PB*n*.

| Arduino pin | Port | Physical pin | Notes |
|---|---|---|---|
| 0 | PB0 | 5 | MOSI |
| **1** | **PB1** | **6** | **Onboard LED** · also MISO — LED flickers during upload (normal) |
| 2 | PB2 | 7 | SCK |
| 3 | PB3 | 2 | free GPIO |
| 4 | PB4 | 3 | free GPIO |
| 5 | PB5 | 1 | RESET (don't repurpose, see fuse warning) |

Test sketch (`~/Arduino/blink_p1/blink_p1.ino`) — blinks the onboard LED, confirmed working:

```cpp
const uint8_t LED = 1;            // onboard LED on PB1
void setup() { pinMode(LED, OUTPUT); }
void loop()  { digitalWrite(LED, HIGH); delay(500); digitalWrite(LED, LOW); delay(500); }
```

---

## 4. The speed rule (why a fresh chip "doesn't answer")

**ISP clock (SCK) must be below ¼ of the chip's own clock.**

- A factory ATtiny85 runs the 8 MHz internal oscillator ÷ 8 = **1 MHz** (CKDIV8 fuse programmed, `lfuse=0x62`) → max ISP clock ≈ 250 kHz.
- USBasp defaults to **375 kHz** → too fast → *"avrdude error: program enable: target does not answer (0x01)"*, even with perfect wiring.
- Fix: slow the programmer with `-B 125kHz` (avrdude reported an actual SCK of ~93.75 kHz).
- After switching the chip to 8 MHz (section 6), the default speed works again.

Diagnosing from the signature:

| Result | Meaning |
|---|---|
| `device signature = 0x1e930b (probably t85)` | OK — chip answered and is an ATtiny85 |
| "target does not answer", signature `0x000000` at *every* speed | wiring, power or jumper problem (or RSTDISBL set) |
| "does not answer" at default but `0x1e930b` with `-B 125kHz` | the speed rule above |

---

## 5. Working with a factory chip (1 MHz), using avrdude directly

`arduino-cli upload -P usbasp` can't pass `-B` (ATTinyCore's USBasp entry has an empty `extra_params`), so on a 1 MHz chip compile with arduino-cli and flash with avrdude:

```bash
avrdude -c usbasp -p t85 -B 125kHz                          # read signature (expect 0x1e930b)
arduino-cli compile -b ATTinyCore:avr:attinyx5:chip=85,clock=1internal --output-dir out <sketch_dir>
avrdude -c usbasp -p t85 -B 125kHz -U flash:w:out/<sketch>.ino.hex:i    # writes AND verifies
```

- Build for the **clock the chip currently has** (`clock=1internal`), otherwise `delay()` timing is 8× off.
- ATTinyCore's *Clock Source* menu is "only set on bootload": it affects the build timing constants, not the fuses. Flashing a sketch never changes fuses.
- Extra verification: `avrdude -c usbasp -p t85 -U flash:v:<file>.hex:i`.

---

## 6. Fuses

### Read (always do this first)

```bash
avrdude -c usbasp -p t85 -B 125kHz -U lfuse:r:-:h -U hfuse:r:-:h -U efuse:r:-:h
```

| Fuse | Factory | After change to 8 MHz |
|---|---|---|
| `lfuse` | `0x62` | **`0xE2`** |
| `hfuse` | `0xDF` | `0xDF` (unchanged) |
| `efuse` | `0xFF` | `0xFF` (unchanged) |

### Change to 8 MHz internal, no divider (done and verified)

```bash
avrdude -c usbasp -p t85 -B 125kHz -U lfuse:w:0xE2:m     # writes + verifies; only CKDIV8 changes
```

Decoding `lfuse` (0 = programmed): bit7 CKDIV8 · bit6 CKOUT · bits5:4 SUT · bits3:0 CKSEL.
`0x62` = CKDIV8 on, SUT=10, CKSEL=0010 (8 MHz internal) → 1 MHz. `0xE2` = same with CKDIV8 off → 8 MHz.

`hfuse 0xDF` = RSTDISBL off (reset pin usable), DWEN off, **SPIEN programmed (ISP enabled)**, WDTON off, EESAVE off, BOD disabled.

### ⚠ Fuse warnings

- **Never program RSTDISBL** (hfuse bit 7 = 0): pin 1 becomes a GPIO and ISP stops working — the chip then needs a high-voltage programmer to recover.
- **Never clear SPIEN** (hfuse bit 5 = 1): ISP programming is disabled, same lock-out.
- Always read the fuses first and compare with the expected value before writing; write only the byte you mean to change.
- External-clock CKSEL settings with no clock source connected also make the chip unreachable.

---

## 7. Everyday workflow (after the 8 MHz fuse change)

```bash
# sketch → hex → flash, one command:
arduino-cli compile -b ATTinyCore:avr:attinyx5:chip=85,clock=8internal -P usbasp --upload ~/Arduino/blink_p1
```

Useful variants:

```bash
arduino-cli compile -b ATTinyCore:avr:attinyx5:chip=85,clock=8internal ~/Arduino/blink_p1     # build only
arduino-cli board details -b ATTinyCore:avr:attinyx5 --list-programmers                       # lists "usbasp"
arduino-cli upload -b ATTinyCore:avr:attinyx5:chip=85,clock=8internal -P usbasp --dry-run -v <sketch_dir>   # shows the avrdude command
```

Blink sketch size at 8 MHz: 464 bytes of 8192.

---

## 8. One-time setup (already done on the laptop)

```bash
arduino-cli config add board_manager.additional_urls http://drazzy.com/package_drazzy.com_index.json
arduino-cli core update-index
arduino-cli core install ATTinyCore:avr      # also pulls avr-gcc 7.3.0 from arduino:avr
```

- Board package: **ATTinyCore** by Spence Konde. Index URL above (`drazzy.com`; its TLS certificate lapsed 2026-10-20 to 2026-10-30 — during that time *every* arduino-cli command failed with "Error initializing instance" until the URL was removed: `arduino-cli config remove board_manager.additional_urls <url>`).
- Fallback if the index is down: ATTinyCore 1.5.2 from GitHub, `avr/` folder copied to `~/Arduino/hardware/ATTinyCore/avr`. Delete that folder once the index works again (it shadows the index version).
- USB access: user in `plugdev`; avrdude's `60-avrdude.rules` covers the USBasp (`16c0:05dc`). A new group needs a re-login (on KDE, possibly a reboot).

---

## 9. Troubleshooting checklist

1. `lsusb | grep 16c0:05dc` — USBasp visible? (If not: cable, port, udev/permissions.)
2. `avrdude -c usbasp -p t85` — answers? If "does not answer", retry with `-B 125kHz`.
3. Still `0x000000`? Target power (JP1 jumper), MISO/MOSI swap, loose breadboard wire, chip orientation, 10-pin ↔ 6-pin adapter orientation.
4. Signature fine but sketch does nothing? Wrong `clock=` for the current fuses (timing off), or a pin conflict with ISP lines (PB0/PB1/PB2 are MOSI/MISO/SCK while the programmer is attached).
5. After fuse changes, remember the new max ISP speed: 8 MHz chip → default 375 kHz is fine again.
