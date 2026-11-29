# Arduino Pro Micro (ATmega32U4) — programming reference

Tested on the laptop, **2026-11-01**: upload with `arduino-cli`, the new sketch confirmed running by reading its heartbeat over USB serial, and the alternating RX/TX LEDs confirmed by eye. Board: Pro Micro clone, **5 V / 16 MHz** (**verified by the owner**; consistent with the USB ID and a stable 16 MHz build).

Versions used: arduino-cli 1.5.1 · core `arduino:avr` 1.8.8 · bundled avrdude 8.0.0-arduino1 · Caterina bootloader ("CATERIN" 1.0).

---

## 1. Quick start

```bash
arduino-cli compile -b arduino:avr:leonardo <sketch_dir>
arduino-cli upload  -b arduino:avr:leonardo -p /dev/ttyACM0 <sketch_dir>          # or: compile ... --upload -p /dev/ttyACM0
serial-capture /dev/ttyACM0 -b 115200 -t 5                                        # read the board's output (no terminal needed)
```

- **FQBN `arduino:avr:leonardo`** works for the 5 V / 16 MHz Pro Micro (same ATmega32U4 and Caterina bootloader as the Leonardo). `arduino:avr:micro` is the other close match; its pin definitions differ slightly.
- Upload goes over **USB serial, not ISP**: no programmer, no `-P`, no fuse changes. Flash is 32 KB minus the 4 KB bootloader (28672 bytes available to sketches).
- Find the port first: `arduino-cli board list` (or `ls /dev/ttyACM*`). Pass it with `-p`.

---

## 2. What the USB IDs tell you

| State | USB ID | Product string | Port |
|---|---|---|---|
| **Bootloader** (Caterina) | `1b4f:9206` | SparkFun "USB IO Board" | `/dev/ttyACM0` |
| Running a Leonardo-core sketch | `2341:8036` | Arduino "Leonardo (CDC ACM, HID)" | `/dev/ttyACM0` |

- A **new or blank board stays in the bootloader** (it enumerated as "USB IO Board" on plug-in, twice, a minute apart). Once it has a sketch, the bootloader only waits about **8 seconds** after power-up/reset, then starts the sketch.
- `arduino-cli board list` shows the port as "Serial Port (USB) / Unknown" while in the bootloader state (no FQBN is reported).
- On this **verified 5 V / 16 MHz** board the bootloader enumerated as `1b4f:9206`, so that is the 5 V bootloader ID (SparkFun's 3.3 V / 8 MHz boards use different IDs; their full table was not consulted).

---

## 3. How the upload works (what arduino-cli ran)

```
avrdude -patmega32u4 -cavr109 -P /dev/ttyACM0 -b57600 -D -V -U flash:w:<sketch>.hex:i
```

- Programmer **avr109** (Caterina), signature read `1E 95 87` = ATmega32U4.
- For a board running a sketch, arduino-cli first opens the port at **1200 baud** and closes it ("1200-bps touch"); the sketch resets into the bootloader and the tool waits for the port to reappear. A board already in the bootloader skips that.
- The Arduino core passes **`-V` (no verify)** for this bootloader, so avrdude does not read the flash back. The real check is running the sketch (section 5).
- Result of the test upload: 4594 bytes written in 0.34 s, sketch 16% of flash.

---

## 4. Onboard LEDs (pin numbers on the Leonardo core)

There is **no pin-13 LED** on a Pro Micro. It has two small LEDs, both **active-LOW** (`LOW` = on):

| LED | Arduino pin | Port | Macro |
|---|---|---|---|
| RX | 17 | PB0 | `LED_BUILTIN_RX` |
| TX | 30 | PD5 | `LED_BUILTIN_TX` |

Test sketch used (`~/Arduino/promicro_test/promicro_test.ino`): alternates the two LEDs every 500 ms and prints a heartbeat over USB serial:

```cpp
#ifdef LED_BUILTIN_RX
  const uint8_t LED_RX = LED_BUILTIN_RX;
#else
  const uint8_t LED_RX = 17;
#endif
#ifdef LED_BUILTIN_TX
  const uint8_t LED_TX = LED_BUILTIN_TX;
#else
  const uint8_t LED_TX = 30;
#endif
unsigned long n = 0;

void setup() {
  pinMode(LED_RX, OUTPUT);
  pinMode(LED_TX, OUTPUT);
  Serial.begin(115200);
  unsigned long t0 = millis();
  while (!Serial && millis() - t0 < 3000) { }   // don't hang forever if nobody opens the port
}
void loop() {
  digitalWrite(LED_RX, LOW);  digitalWrite(LED_TX, HIGH);
  Serial.print(F("promicro heartbeat ")); Serial.print(n++); Serial.println(F("  RX on"));
  delay(500);
  digitalWrite(LED_RX, HIGH); digitalWrite(LED_TX, LOW);
  Serial.print(F("promicro heartbeat ")); Serial.print(n++); Serial.println(F("  TX on"));
  delay(500);
}
```

### Breathing alternation (`~/Arduino/promicro_breathe/promicro_breathe.ino`)

RX and TX fade in antiphase (`BREATH_MS` = 3000, owner prefers it to 4000; squared-triangle curve). Neither pin has hardware PWM, so it is software PWM in `loop()` (8-bit counter from `micros()>>3`, ~488 Hz, active-low compare). No serial output. **Tested 2026-11-01:** compiles (4390 B, 15%), uploads with arduino-cli and the Arduino IDE, effect confirmed by the owner.

**Failed attempt:** adding `Serial.print` of both levels every 10 ms (for the IDE Serial Plotter) uploaded and streamed correctly, but the owner saw **no breathing effect**. The software PWM loop is too timing-sensitive for that printing, so it was reverted. Plotting would need a different approach (timer-interrupt PWM, or printing much less often); untried.

### Breathing + Serial Plotter (`~/Arduino/promicro_breathe_plot/promicro_breathe_plot.ino`)

Separate sketch, same effect, but the PWM runs in a **Timer1 CTC interrupt** (62.5 kHz tick, 7-bit counter, ~488 Hz, direct `PORTB`/`PORTD` writes), so `loop()` can print `RX:<0-255>,TX:<0-255>` every 10 ms for the IDE Serial Plotter without touching the PWM timing. **Tested 2026-11-01:** compiles (4448 B), uploads, `serial-capture` reads the expected antiphase values. LED effect and Arduino IDE Serial Plotter view **confirmed by the owner** (2026-11-01). Untried: plotting from the software-PWM sketch with less frequent prints.

---

## 5. Verifying an upload

```bash
sleep 3; lsusb | grep -iE '2341|1b4f'        # expect 2341:8036 Leonardo (the sketch is running)
serial-capture /dev/ttyACM0 -b 115200 -t 5   # expect the heartbeat lines, alternating "RX on" / "TX on"
```

Observed after the test upload: `2341:8036 Leonardo (CDC ACM, HID)` and lines like `promicro heartbeat 15  TX on`, `…16  RX on`, … (counter already at 15 after the 3 s wait, consistent with 2 lines per second).

**LEDs confirmed by eye** (owner, 2026-11-01): the RX and TX LEDs alternate as expected, matching the serial output, so the active-low pin mapping in section 4 is correct for this board.

---

## 6. Pitfalls and recovery

- **The port number can change** between bootloader and sketch states, and if other ACM devices are present. Re-check `ls /dev/ttyACM*` before each upload; arduino-cli prints "New upload port: …".
- **Sketch that breaks USB** (e.g. disables interrupts, blocks forever, or a wrong clock): the 1200-baud touch no longer works. Force the bootloader by **double-tapping RESET to GND** (the board then shows `1b4f:9206` for ~8 s) and upload immediately. *(SparkFun's documented procedure; not exercised here.)*
- `while (!Serial)` blocks until a program opens the port; use a timeout (as above) if the board must run unattended.
- **ModemManager** is active on the laptop and SparkFun's vendor ID `1b4f` is **not** in `/etc/udev/rules.d/40-mcu-dev.rules` (only `2341` is). It did **not** interfere here. If an upload ever fails with "port busy" or timeouts, add `ATTRS{idVendor}=="1b4f", ENV{ID_MM_DEVICE_IGNORE}="1"` to that file (system file; then `sudo udevadm control --reload-rules`).
- **3.3 V / 8 MHz Pro Micro:** do not use the 16 MHz `leonardo` build. It needs SparkFun's AVR boards package (FQBN `SparkFun:avr:promicro` with the 3.3 V option), which is **not installed**: add SparkFun's board index URL to arduino-cli first. Untested.
- Group access: your user needs `dialout` (already active on the laptop).
