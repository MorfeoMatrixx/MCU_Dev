# ESP-01 (ESP8266EX) with ESPHome — reference

Tested 2026-11-23 (Pop!_OS laptop): flash read, first flash over USB serial, Wi-Fi join, mDNS, log streaming. Relay, switch and spare output are **not yet tested** (see Status).

Versions: ESPHome 2026.11.0 (pipx, `~/bin/esphome`) · esptool 5.6.0 · CH340 USB adapter `1a86:7523`.
Module: ESP8266EX, 26 MHz crystal, 1 MB Puya flash, MAC `b4:e6:2d:23:05:42` (factory firmware was Tasmota).

Files: `esphome/esp01-test.yaml` (config) · `esphome/secrets.yaml` (Wi-Fi + keys, mode 600, never share) · `esphome/backup/esp01-b4e62d230542-original-1MB.bin` (Tasmota image, may contain old Wi-Fi credentials).

## 1. Pin map

| GPIO | Use | Status |
|---|---|---|
| 0 | relay (boot strap, must be HIGH at boot) | untested |
| 2 | onboard LED, active-low, on = Wi-Fi connected (boot strap, HIGH at boot) | **tested** |
| 3 (RX) | switch to GND, internal pull-up, 50 ms debounce, toggles relay | untested |
| 1 (TX) | spare output (LED / 2nd relay; pulses at power-up) | untested |

`logger: baud_rate: 0` frees GPIO1/3, so there is no serial log. Use `esphome logs esp01-test.yaml --device esp01-test.local`.

## 2. Commands

```bash
cd ~/Electronics/MCU_DEV/esphome
esphome compile esp01-test.yaml
esphome run esp01-test.yaml --device esp01-test.local     # OTA (normal)
esphome upload esp01-test.yaml --device /dev/ttyUSB0      # USB serial (adapter PGM switch ON)
esptool --port /dev/ttyUSB0 read-flash 0 0x100000 backup.bin
```

Firmware is 422 KB of 1 MB: OTA fits but is tight, so avoid adding `web_server`.

## 3. Gotchas seen

- **Adapter PGM/program switch:** this adapter has no working RTS/DTR auto-reset. After a serial flash the chip stayed in download mode until the switch was released and the adapter replugged.
- The adapter dropped off USB once during the first upload attempt (re-enumerated about 10 s later). Retrying worked.
- With serial logging off, boot problems are invisible: first check the LED, then `esphome logs` over Wi-Fi.
- Wi-Fi must be 2.4 GHz.
- Restore Tasmota: `esptool --port /dev/ttyUSB0 write-flash 0 esphome/backup/esp01-b4e62d230542-original-1MB.bin`.

## 4. Second module: esp02-test (512 KB flash)

Done 2026-11-24. Same procedure and pin map as above (`esphome/esp02-test.yaml`, board `esp01`, own keys `*_esp02` in `secrets.yaml`).

- ESP8266EX, 26 MHz, **512 KB** GigaDevice flash (`c8 4013`), MAC `18:fe:34:9b:6a:c6`. Original image saved as `esphome/backup/esp01-18fe349b6ac6-original-512KB.bin` (it was not Tasmota; no known strings).
- Firmware is 422 KB of 499 KB. **OTA does not fit**: every update is over USB (`esphome upload esp02-test.yaml --device /dev/ttyUSB0`, adapter PGM on, replug to enter and to leave programming mode). `ota:` stays in the config but cannot be used until the config shrinks.
- Tested: serial flash, Wi-Fi join (192.168.1.192), mDNS, log streaming. Relay/switch/spare pin untested.
- Telling the two ESP-01 variants apart: run `esptool flash-id` (1 MB Puya `85 6014` vs 512 KB GD `c8 4013`) and pick the matching `board:`.
- OTA on 512 KB was measured (2026-11-24) and **does not fit**: OTA needs free flash for a full second image, so the firmware must be under about 250 KB. Trials: full config 422 KB; without captive portal/fallback AP 379 KB; plus logger level WARN 373 KB; plus no API encryption 330 KB (the floor for Wi-Fi + API + mDNS on this core). Use USB updates, or swap in a 1 MB module for OTA.

### esp02-test as a Wi-Fi call button (2026-11-24)

Config `esphome/esp02-test.yaml`. Logic lives in Home Assistant; the device only reports events.

- `Button` event entity: `single`, `double`, `long` (GPIO3 to GND, pull-up, 50 ms debounce) and `power_on`. A single press also toggles the `Relay` (GPIO0). `Spare` (GPIO1) is a plain switch. Onboard LED = Wi-Fi up.
- `power_on` fires once per power-up, only for a client named "Home Assistant", after the connection has been stable for 3 s. First version fired on any client (including `esphome logs`) and was lost when HA dropped and reconnected within 0.1 s; fixed. Tested: `power_on` arrives in HA after power-up.
- Use in HA: automation trigger = `Button` event type `power_on`, action = turn on a virtual switch (the TV media playback hangs off it). Backup trigger: the device entities going unavailable to available.
- Not covered: HA down at the moment of power-up loses the event. Do not run `esphome logs` before HA connects when testing `power_on` on an older build.

**Status (2026-11-24):** tested = flash, Wi-Fi, HA integration, `power_on` event, onboard LED. **Untested, nothing wired yet:** button presses (`single`/`double`/`long`, GPIO3), Relay (GPIO0, polarity unknown), Spare (GPIO1) on both modules. Hardware to be connected and checked next.

### Pin map correction for esp02-test (2026-11-26)

The 512 KB module is an original AI-Thinker-style ESP-01: its blue LED is on **GPIO1 (TX)**, active-low, not GPIO2 as on the 1 MB ESP-01S (`esp01-test`). First flash assumed GPIO2, so the "Spare" switch (GPIO1) lit the LED instead. Fixed in `esp02-test.yaml`:

| GPIO | esp02-test | Status |
|---|---|---|
| 1 (TX) | onboard LED, Wi-Fi status, inverted | **tested** (lit when connected, 2026-11-26) |
| 2 | switch "LED", inverted (OFF = pin HIGH, as the boot strap needs) | untested, nothing wired |
| 0 | Relay | untested, nothing wired |
| 3 (RX) | button (single/double/long events) | untested, nothing wired |

Boot straps: GPIO0 and GPIO2 must be HIGH at power-up. Nothing connected: the internal pull-ups are enough (the module boots with both floating). With a transistor/relay driver on either pin, add a 10 kΩ pull-up to 3.3 V so the driver cannot pull it low at boot. Not checked against the module schematic.

Flashing with this adapter (manual PGM switch + reset button, no RTS): set PGM, press reset, then `esptool --before no-reset --after no-reset write-flash -z 0x0 .esphome/build/esp02-test/.pioenvs/esp02-test/firmware.factory.bin`, then set RUN and press reset.

### esp01-test reflashed as call button, same sketch as esp02 (2026-11-26)

`esphome/esp01-test.yaml` now matches `esp02-test.yaml` (Button event with single/double/long/power_on, Relay, LED switch) with the ESP-01S pin map and **OTA enabled** (1 MB). Previous config kept in `esphome/backup/esp01-test.previous.yaml`. Flashed over USB with the manual PGM/reset setup (`--before no-reset --after no-reset`); the old "Spare" switch on GPIO1 is now "LED" (inverted).

| GPIO | esp01-test (SUPERSEDED, see correction below) | Status |
|---|---|---|
| 2 | onboard LED, Wi-Fi status, inverted | tested (module online, Wi-Fi joined; IP changed .181 to .33, mDNS name unchanged) |
| 0 | Relay | untested, nothing wired |
| 3 (RX) | button | untested, nothing wired |
| 1 (TX) | switch "LED", inverted | untested, nothing wired |

Update over Wi-Fi from now on: `cd ~/Electronics/MCU_DEV/esphome && esphome run esp01-test.yaml --device esp01-test.local`.

### Correction: esp01-test LED is also on GPIO1 (2026-11-26)

The ESP-01S (1 MB) module `esp01-test` has its blue LED on **GPIO1**, same as esp02 — the earlier claim that the 1 MB ESP-01S uses GPIO2 was wrong for this module (found when the "LED" switch on GPIO1 controlled the onboard LED while Wi-Fi was up and the LED was off). The very first flash only *looked* right: the old unused GPIO1 output idled low, which lit the active-low LED. Both modules now share one pin map: GPIO1 = Wi-Fi status LED (inverted), GPIO2 = switch "LED" (inverted, boot strap HIGH), GPIO0 = Relay, GPIO3 = button. Applied over OTA. Do not infer the LED pin from the module's flash size; test it by toggling a switch.
Confirmed 2026-11-26: esp01-test GPIO1 LED lights on Wi-Fi connect (**tested**). Still untested on both modules: Relay (GPIO0), button (GPIO3), "LED" switch (GPIO2); nothing wired.
