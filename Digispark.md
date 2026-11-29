# Digispark (ATtiny85, Micronucleus bootloader) — programming reference

First used on the laptop **2026-11-01**. USB dongle with the **Micronucleus** bootloader (v2.5 tool bundled with ATTinyCore). Programmed over USB: **no USBasp/ISP, no fuse changes** — ISP would erase the bootloader.

## 1. Quick start

```bash
arduino-cli compile -b ATTinyCore:avr:attinyx5micr --output-dir <scratch> <sketch_dir>
~/.arduino15/packages/ATTinyCore/tools/micronucleus/2.5-azd1b/micronucleus --run --timeout 60 <scratch>/<sketch>.ino.hex
# ...then PLUG IN the Digispark when it waits for the device
# or the same via arduino-cli (unplug first):
arduino-cli upload -b ATTinyCore:avr:attinyx5micr --input-dir <scratch> <sketch_dir>
```

- FQBN `ATTinyCore:avr:attinyx5micr` ("ATtiny85 (Micronucleus / DigiSpark)"); defaults used: clock **16.5 MHz tuned off USB**, millis enabled.
- **The bootloader is only visible for ~5 s after plug-in.** Start the upload with the board *unplugged*, then plug it in. `--run` starts the sketch right after upload.
- USB access: the rule for `16d0:0753` ships in the avrdude/PlatformIO udev rules (`uaccess`), no extra setup needed.

## 2. LED

Onboard LED on **P1 (PB1)**, active-HIGH. PB1 is a hardware PWM pin, so plain `analogWrite(1, x)` works. Older revs have it on P0. Sketch: `~/Arduino/digispark_breathe/digispark_breathe.ino` (768 B, `BREATH_MS` 3000).

## 3. Status

**Tested 2026-11-01:** compiles, micronucleus upload completes ("Micronucleus done"). Breathing effect on P1 **confirmed by the owner** (2026-11-01). **arduino-cli upload also tested** (2026-11-01): `arduino-cli upload -b ATTinyCore:avr:attinyx5micr --input-dir <scratch> <sketch_dir>` calls the same micronucleus tool; unplug first, plug in when it connects. Device reported bootloader firmware 2.3, signature `0x1e930b` (ATtiny85), 6522 B available to sketches.

## 4. Bootloader version check and upgrade

- **Check:** `arduino-cli upload -v ...` (or the `micronucleus` CLI) prints `Device has firmware version X` once connected. USB ID alone (`16d0:0753`, seen for ~5 s after plug-in) only proves a Micronucleus bootloader is present.
- Two boards seen 2026-11-01: board 1 = **2.3** (6522 B free), board 2 = **1.6** (6012 B free, older Digispark-era bootloader).
- **Upgrade tested (board 2, 2026-11-01), no programmer needed:**
  ```bash
  micronucleus --run --timeout 60 ~/.arduino15/packages/ATTinyCore/hardware/avr/1.5.2/bootloaders/micronucleus/upgrade-t85_entry_on_power_on_no_pullup_fast_exit_on_no_USB.hex
  ```
  (unplug first, plug in when prompted; then re-upload your sketch, which prints the new version). Result: **1.6 → 2.5**, signature `0x1e930b`, free space 6012 → **6586 B**, sketch uploads normally; **breathing effect confirmed by the owner** after the upgrade (2026-11-01).
- Upstream's README does not say a v1.x bootloader can take this image; it worked here, but a failed upgrade would need ISP recovery (USBasp: MISO P1, MOSI P0, SCK P2, RESET P5, 5V, GND; `-B 125kHz`; never touch RSTDISBL/SPIEN). Board 1 (2.3) was not upgraded.
- This image is the "entry on power-on, no pull-up, fast exit on no USB" variant: the bootloader starts on power-on only (not on reset) and exits quickly with no USB host. Upload flow is the same: unplug, start upload, plug in.

### Source of the new firmware

- **File used:** `upgrade-t85_entry_on_power_on_no_pullup_fast_exit_on_no_USB.hex`, shipped inside the installed **ATTinyCore 1.5.2** package: `~/.arduino15/packages/ATTinyCore/hardware/avr/1.5.2/bootloaders/micronucleus/` (6316 B). No download was needed. The non-`upgrade-` file of the same name is the plain bootloader image, for burning with an ISP programmer (recovery).
- **Upload tool:** the `micronucleus` v2.5 CLI bundled with ATTinyCore (`~/.arduino15/packages/ATTinyCore/tools/micronucleus/2.5-azd1b/micronucleus`).
- **Upstream project:** Micronucleus (https://github.com/micronucleus/micronucleus); its README says the `firmware/upgrade` hex files upgrade an existing bootloader over USB with the micronucleus tool, and lists v2.6 (Nov 2021) as the latest documented release. ATTinyCore's copy reports itself as firmware **2.5** on the device; I did not check whether a newer upgrade image exists upstream, and I did not compare ATTinyCore's file with the upstream one.
- A newer ATTinyCore release may bundle a newer bootloader; the same command with the new file would apply (untested).

## 5. USB serial (DigiCDC) and the baud finder

- **USB serial needs a V-USB library; ATTinyCore ships none.** `DigisparkCDC` (from `github.com/digistump/DigistumpArduino`, `digistump-avr/libraries/DigisparkCDC`, cloned 2026-11-01 with the owner's OK) was copied to `~/Arduino/libraries/DigisparkCDC`. It exposes `SerialUSB` (CDC-ACM, VID:PID `16d0:087e`, product "Digispark Serial").
- **Rules of the library:** call `SerialUSB.refresh()` / `.delay()` at least every ~10 ms or the host drops the device; `write()` blocks ~5 ms per character; `refresh()` blocks 1 ms.
- **V-USB owns the ATtiny85 pin-change vector** (D+ on P4), so P0/P1/P2 can't use PCINT. Edge timing is done by polling.
- **Sketch:** `~/Arduino/baudfinder/baudfinder.ino`. Listens on P0 and P2 for `U` (0x55, 8N1 assumed, idle-high TTL): 10 equal edges, baud = 8 bit-times between edges 1 and 9, Timer1 at F_CPU/4. Reports the nearest standard rate (within 4%) after 3 agreeing frames. P1 LED toggles per accepted frame.
- **Status (2026-11-01): tested end to end.** FTDI FT232R (`/dev/ttyUSB0`, TX -> P0, common GND, no VCC) sent `U` x10 at 80 ms spacing; the Digispark's `/dev/ttyACM0` (port opened right after plug-in and held open) reported:

  | sent | reported (measured) |
  |---|---|
  | 300 | 300 (301) |
  | 1200 | 1200 (1207) |
  | 2400 | 2400 (2413) |
  | 4800 | 4800 (4828) |
  | 9600 | 9600 (9655) |
  | 19200 | 19200 (19310) |
  | 38400 | 38400 (38596) |
  | 57600 | 57600 (57895) |
  | 115200 | 115200 (116197) |
  | 230400 | 230400 (234043) |

  Every rate identified correctly; measured values run a consistent ~+0.5% high (clock a little above the assumed 16.5 MHz), +0.9% at 115200 and +1.6% at 230400 (polling resolution). P2 not tested. 460800+ not tested. P1 LED toggles per accepted frame (seen by the owner).
- **Library bug fixed locally (2026-11-01):** stock `DigisparkCDC` `usbPollWrapper` fills its 8-byte `tmp[]` while `index<9`, i.e. it writes `tmp[8]` out of bounds. When the host isn't reading (port closed), more than 8 unsent bytes pile up and the board **wedges until replug** (`Protocol error` on any control request, no reply to anything). Hit with a 57 B and a 26 B banner and with an unread report; never seen with a reader attached. **Patched line 154 of `~/Arduino/libraries/DigisparkCDC/DigiCDC.cpp`: `index<9` -> `index<HW_CDC_BULK_IN_SIZE`** (permanent home: `~/Linux_RPi/EE_Apps_Installation/patches/DigiCDC-index-overflow.patch`; after a fresh clone/re-install run `~/Linux_RPi/EE_Apps_Installation/digisparkcdc-setup.sh`, and `mcu-verify.sh` flags an unpatched library; a symlink sits in `~/Arduino/baudfinder/`); reported upstream as https://github.com/digistump/DigistumpArduino/issues/180 (2026-11-01). After the patch: banner (26 B) and baud reports printed with no reader are held in the 32 B ring buffer and delivered when the port is opened (tested 2026-11-01, port unopened for 20 s after flashing, then unread report, then open + ping: all fine). Keep every message < 32 B.
- **Behaviour of the flashed sketch:** 3 quick P1 flashes at start (= sketch running), banner `baudfinder RX=P0 TX=P2 U 8N1` (30 B; was `baudfinder: send U (8N1)` until 2026-11-01), reply with the same line to any byte from the PC, report `P0: 9600 baud (9646)` after 3 agreeing `U` frames within 1.5 s.
- **Re-test of the final build (2026-11-01), same FTDI setup:** 300->300 (300), 1200->1200 (1201), 2400->2400 (2419), 4800->4800 (4818), 9600->9600 (9646), 19200->19200 (19264), 38400->38400 (38283), 57600->57600 (57592), 115200->115200 (114583), 230400->230400 (234043). Error within ~1.6% everywhere.
- **Test method:** `pyserial` script sends `U` x10 (80 ms apart) from the FTDI at each baud while reading `/dev/ttyACM0`; no picocom needed.

### 5.1 Echo (P0 -> P2), added 2026-11-01

- **Sketch** (`~/Arduino/baudfinder/baudfinder.ino`, 5396 B at first, 5488 B with the timeout and the longer banner): P0 is the only detector input, **P2 is always an output** (idle high). After a valid lock (3 agreeing `U` frames) it prints `echo P0>P2`, turns the P1 LED steady ON and copies the P0 level to P2 in a tight loop (signal repeater: any baud, no UART framing, ~0.5 us delay) until the PC sends any non-NUL byte (`released`, LED off, detector re-armed) **or 60 s pass with no character on P0** (then it re-arms the same way and prints the banner `baudfinder: send U (8N1)` instead of `released`; `ECHO_TIMEOUT_MS` in the sketch). The 3 `U`s that made the lock are not echoed.
- **USB vs timing:** >= 9600 baud the loop runs with IRQs off while a character is on the wire and on in the idle gaps (12 bit-times high), where `usbPoll()` is called directly (not `refresh()`, whose 1 ms delay would drop characters); slow rates keep IRQs on. A continuous stream or a line stuck low starves USB, with a 30 ms cap that hands control back.
- **Tested (FTDI loopback: TX -> P0, P2 -> FTDI RX, USB port open):**

  | baud | typed text (15 ms gaps) | 256-byte block back-to-back (0x00..0xFF) |
  |---|---|---|
  | 300 | exact | exact |
  | 2400 | exact | exact |
  | 9600 | exact | exact |
  | 115200 | 4/34 chars wrong (11.8% over 6 rounds) | exact |
  | 230400 | 8/34 chars wrong (10.8% over 6 rounds) | exact |

  Release with `x` worked at every rate, and USB answered during echo.
- **Known limitation:** at >= 115200 baud, characters sent with idle gaps are corrupted about **11%** of the time **while the PC has the USB port open** (random positions): the host polls the CDC endpoints and each V-USB interrupt (~50 us or more) can swallow a start edge, losing the front of that character. With the USB port **closed**: 1/204 (0.5%) bad at 115200. Back-to-back streams are unaffected (no gaps, so no IRQ window). Not fixed; for clean echo at high rates, run with the port closed (the lock report is held in the buffer and delivered on open).
- **Voltage:** P2 swings to ~5 V (FT232R inputs are 5 V tolerant).
- **60 s timeout, tested 2026-11-01** (FTDI loopback, USB port open): the timer counts from the last character on P0, not from the lock. 9600 baud (IRQ-off path): character at 40 s -> banner at 100.3 s (expected ~100); character at 20 s -> banner at 80.2 s. 2400 baud (IRQ-on path): character at 30 s -> 90.4 s; at 10 s -> 70.3 s. After each timeout the detector relocked at a different baud (19200, 9600) and the echo was byte-exact; `x` still released. Sketch now 5476 B (83%).
- **Gotcha: a terminal left open on the FTDI steals the echo.** Twice in the 2026-11-01 tests the FTDI side misbehaved: once the echo came back empty while the lock worked (the timer reacted to P0), and once a test script died with `device reports readiness to read but returned no data (... multiple access on port?)`. Both times the owner had left **picocom running on `/dev/ttyUSB0`**; it reads the echoed bytes before the test script can, and replugging the FTDI had cleared it. Before a loopback test: `pgrep -a -x picocom; fuser -v /dev/ttyUSB0 /dev/ttyACM0` should print nothing. (An `mtime` change on `/dev/ttyUSB0` is just I/O, not a replug; `ctime` shows when the node was created.)
- **Banner with pins (2026-11-01, flashed, 5488 B):** `baudfinder RX=P0 TX=P2 U 8N1`; shown at start-up, as the reply to any byte, and after the 60 s timeout. Checked: reply to a byte correct; echo exact at 9600 and 2400 after the change.
- **First byte of an unread banner looks lost** (`audfinder ...`): not a firmware bug. `pyserial` (so `serial-capture` too) flushes the tty input in `open()` (`_reset_input_buffer`), which eats the first packet that arrives as the port activates. The reply to a byte, sent after the open, is complete. A terminal program may or may not flush the same way.

## 6. Digispark on the uConsole (keyboard-port risk)

The uConsole's built-in keyboard is a CDC-ACM serial device (`1eaf:0024`, normally `/dev/ttyACM0`, see `EE_Apps_Installation/README.md`); a Digispark running a `DigiCDC` sketch is also `ttyACM*`, so a hard-coded `/dev/ttyACM0` could open the keyboard if the numbers swap. Flashing with micronucleus uses libusb (`16d0:0753`) and no serial port; a Digispark sketch without USB serial creates no `ttyACM` at all.

**Observed 2026-11-01 (sysfs/`lsusb`/kernel log only, no port opened):** uConsole booted first, keyboard = `ttyACM0` (hub port 1-1.1, by-id `usb-ClockworkPI_uConsole_20230713-if01`); Digispark plugged in later = `ttyACM1` (hub port 1-1.4, by-id `usb-digistump.com_Digispark_Serial-if00`), kept `ttyACM1` across its second enumeration (bootloader -> sketch). **Not tested:** plugging the Digispark before boot, keyboard reset, suspend/resume (the swap cases).

Rules: use `/dev/serial/by-id/...` for the Digispark, never a bare `ttyACM0`; run `mcu-port --list` before any serial access; plug the Digispark in after boot.

## 7. baudscan: baud finder for ordinary text (done and tested, 2026-11-22)

`~/Arduino/baudscan/` (`baudscan.ino` + portable `scan_core.h` + `test/sim.cpp`): the `baudfinder` successor for devices that send a banner or number stream instead of `U`. Wire the device's TX to **P0** (+ common GND, idle-high TTL, **8N1 only**). It polls P0, captures up to 136 pulse widths (~28 characters) when traffic starts, tries **every** standard rate (300..230400) as a UART decoder at several frame alignments, and prints the best 4 with a score and the text each one decodes to:

```
136 edges, shortest pulse ~14784 baud
*9600  ok 22/22 txt 22  Hello, DUT v1.2 ready
 4800  ok 4/7 txt 4  m?F??\*
```
`*` = clear winner (>= 10 decoded frames, score >= 70, 15 above every runner-up that has >= 5 frames); otherwise `no clear winner: judge the text`. `|` = line feed, `?` = framing error, `.` = unprintable byte. Power-cycle the device under test to rescan; any byte from the PC repeats the banner `baudscan RX=P0 8N1 text`. 3 quick P1 flashes at start; P1 toggles per scanned burst.

- **Separate sketch, not a mode of baudfinder:** 6304 B = 95% of flash (baudfinder is 83%), RAM 376 B, 136 B left for the stack. A `STACKDBG` build (`--build-property "compiler.cpp.extra_flags=-DSTACKDBG"`, 98% flash) paints the stack and prints `stack free N` on any PC byte: **minimum measured 26-29 B free** over full sweeps (the first version had 5 B and was trimmed).
- **How it works (and what failed first):** the pulse widths are stored one byte each in a unit chosen from the first 16 pulses (1 bit = 12..23 units); those first 16 are kept raw and converted only after the capture, because converting mid-capture distorted the next pulses at fast rates. Candidate rates are NOT chosen from the shortest pulse: on the real hardware an interrupt/`usbPoll()` can delay one edge and make a pulse far too short (9600 measured as "24122 baud"), which excluded the right rate. Frame alignment is searched (start pulses 0,2,..10) because a digit stream starting one bit out of step decodes with valid stop bits and all-wrong bytes.
- **Tested on the laptop (`test/sim.cpp`, same `scan_core.h`):** 14 rates x 3 clock errors x back-to-back/gappy, with ISR-delayed edges, per-edge processing lag and 25% missed start edges: text streams top-1 correct 149-153/156 (rates <= 115200), 4-character `OK\r\n` 138/156; verdict 'clear' and right 488, **'clear' but wrong 0**, 'no clear winner' 136 of 624.
- **Tested on hardware (FTDI FT232R, TX -> P0, USB port open, three streams: banner, numbers, AT-style reply):** debug build, 21 runs at 1200/4800/9600/19200/38400/57600/115200: right rate top-1 in all 21, `*` in 19 (the two without it had a single-frame runner-up, fixed in the verdict). **Final release build, 9 runs at 9600/38400/57600: right rate top-1 and `*` in all 9.** Text readable throughout; occasional single-bit slips at the highest rates (`AT(GMR`, `HeLlo`), and the first character is sometimes lost (`ello, DUT`). 230400 not tested; expect it to fail (the capture loop can't follow 4 us bits), and it may fail confidently.
- **Gotchas found while testing:**
  - **Flash with the TTL wires removed.** With the FTDI wires on the Digispark header, the Digispark (and once the FTDI cable itself) failed to enumerate: `Device not responding to setup address`, `error -71`, `unable to enumerate USB device`. Wires touching/near P3/P4/5 V on the header are the suspect. Procedure that worked: wires off -> upload -> check `/dev/ttyACM0` -> connect GND, check the kernel log, connect TX -> P0, check again.
  - **The bootloader window is ~5 s and this bootloader variant exits fast if the first enumeration stumbles.** Start the upload first, unplug the Digispark, wait ~3 s, plug it in firmly; if the log shows `16d0:087e` without a `16d0:0753` before it, the window was missed (the upload then times out): retry.
  - A Digispark that is already plugged in cannot be flashed; the upload only sees the bootloader device.
  - ATTinyCore writes `<sketch>.ino.lst` into the sketch folder on every compile; delete it.
- **Limits:** 8N1, idle-high TTL only; rates up to 115200; ~28 characters per scan; a burst ends at 40 ms of silence (0.6 ms minimum at fast rates, where IRQs are off during the capture), so a device that pauses mid-banner gives several short scans.
