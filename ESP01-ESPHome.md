# ESP-01 + ESPHome: two Wi-Fi call-button modules

Reference for the two ESP-01 modules running ESPHome 2026.11.0 and talking to Home Assistant. Both run the same logic (a Wi-Fi button that reports press events, plus a relay output and a spare output). They differ only in flash size, so only one can be updated over Wi-Fi.

Last updated 2026-12-02. Anything marked **untested** has not been checked on real hardware. The history of how this was built is in `_archive/ESP01-ESPHome.session-log-2026-12-02.md.OLD`.

---

## 1. The two modules

| | **esp01-test** | **esp02-test** |
|---|---|---|
| Chip | ESP8266EX, 26 MHz crystal | ESP8266EX, 26 MHz crystal |
| Flash | **1 MB** (Puya, ID `85 6014`) | **512 KB** (GigaDevice, ID `c8 4013`) |
| MAC | `b4:e6:2d:23:05:42` | `18:fe:34:9b:6a:c6` |
| ESPHome board | `esp01_1m` | `esp01` |
| Config | `esphome/esp01-test.yaml` | `esphome/esp02-test.yaml` |
| mDNS name | `esp01-test.local` | `esp02-test.local` |
| Firmware size | 427 KB of 1 MB | 427 KB of 499 KB (85%) |
| Updates | **OTA over Wi-Fi** | **USB only** (no room for a second image) |
| Mounted on | bare module | carrier board with the test wiring |
| Factory firmware | Tasmota | not recognisable (no known strings) |
| Backup of factory flash | `esphome/backup/esp01-b4e62d230542-original-1MB.bin` | `esphome/backup/esp01-18fe349b6ac6-original-512KB.bin` |

Both modules have the blue LED on **GPIO1 (TX)**, not GPIO2. Don't infer the LED pin from the flash size; test it by toggling a switch.

IP addresses come from DHCP and change; always use the `.local` name. Identify an unknown module with `esptool flash-id`: 1 MB `85 6014` is esp01-test, 512 KB `c8 4013` is esp02-test.

Why esp02-test can't do OTA: ESP8266 OTA needs free flash for a second full image, so the firmware would have to be under about 250 KB. The smallest build that still has Wi-Fi + API + mDNS was 330 KB (no fallback AP, no API encryption), so no config change makes it fit. A 1 MB module (like esp01-test) is the fix.

---

## 2. Pinout (identical on both)

Only four GPIOs of the ESP8266 are available on an ESP-01.

| GPIO | Function in firmware | Active level | Limitations |
|---|---|---|---|
| **GPIO0** | `Relay` switch (HA) | **low = on** (inverted) | Boot strap: must be HIGH at reset, otherwise the chip enters download mode. Don't let anything pull it low at power-up. Pin is HIGH during boot, then the firmware holds it HIGH (relay off). |
| **GPIO1** (TX) | Onboard blue LED = Wi-Fi status | low = lit (inverted) | UART TX; serial logging is disabled so the pin is free. The boot ROM prints at 74880 baud at power-up, so the LED flickers briefly then. |
| **GPIO2** | `LED` switch (HA) | **low = on** (inverted) | Boot strap: must be HIGH at reset. OFF = pin HIGH. For an external LED or second relay. |
| **GPIO3** (RX) | Button input | closed to GND = pressed | UART RX; internal pull-up (no external resistor needed). 50 ms debounce. |

Other limits: no GPIO16, so no deep-sleep wake (the module must stay powered, about 70 mA average and 300 mA peaks while transmitting). The ADC pin isn't broken out. Logging is only available over Wi-Fi (`esphome logs`), because the UART pins are reused.

Boot-strap pull-ups: with nothing connected, the chip's internal pull-ups are enough and both modules boot with GPIO0 and GPIO2 floating. If you connect a transistor or relay driver to either pin, add a **10 kΩ pull-up to 3.3 V** so the driver can't pull the pin low during reset. (Not checked against the module schematic.)

---

## 3. Wiring

### Button (GPIO3)
Momentary switch between GPIO3 and GND. No resistor needed.

### LED switch (GPIO2) — external LED
3.3 V → resistor (about 330 Ω) → LED anode; LED cathode → GPIO2. The switch is active-low, so HA ON lights the LED. The LED also holds GPIO2 high at boot.

### Relay (GPIO0) — **untested**
The firmware drives GPIO0 low for ON. A standard active-high relay module therefore needs an inverter, which also makes the boot state safe (pin HIGH at boot = relay off):

```
3.3 V ──┬── 10 kΩ ──┬── GPIO0          relay-module logic supply ── 4.7–10 kΩ ──┬── relay IN
        │           └── MOSFET gate                                              └── MOSFET drain
                        (BSS138 or 2N7000)                                        MOSFET source ── GND
```

- GPIO0 HIGH (boot, or HA off) → MOSFET on → relay IN pulled low → relay **off**.
- GPIO0 LOW (HA on) → MOSFET off → pull-up takes IN high → relay **on**.
- A MOSFET is preferred over an NPN BJT: a BJT base draws current and, with a small base resistor, can hold GPIO0 near 1.5 V, which is read as low and breaks booting. With a BJT use a base resistor of about 47 kΩ. A 2N7000 can be marginal at 3.3 V; BSS138 is safer.
- **Do not connect an active-high relay module straight to GPIO0** with this firmware: it would be on whenever HA shows off. Without an inverter, set `inverted: false` on the pin.

### Programming dongle
CH340 USB-serial adapter (`1a86:7523`, 3.3 V logic) with two additions: a **PGM/RUN switch** that grounds GPIO0, and a **reset button** from RST to GND. It has no RTS/DTR auto-reset, so the chip cannot be reset by software. Connections: adapter TX → module RX, adapter RX → module TX, 3.3 V, GND, and CH_PD tied to 3.3 V.

---

## 4. Firmware

Both YAML files follow the same structure (only names, secrets, board and OTA differ).

- `esphome`/`esp8266`: board and name. `logger: baud_rate: 0` frees GPIO1/GPIO3.
- `wifi`: SSID and password from `secrets.yaml`, plus a fallback AP and captive portal (`esp0X-test Fallback`) if the Wi-Fi is missing. `on_connect`/`on_disconnect` switch the GPIO1 status LED.
- `api`: encrypted (Noise key per module). Fires the `power_on` event, see below.
- `ota`: ESPHome OTA with a password (works on esp01-test only).
- `switch`: `Relay` (GPIO0) and `LED` (GPIO2), both inverted and always off at boot.
- `binary_sensor` `Switch`: GPIO3 with pull-up, inverted, 50 ms debounce, plus `on_multi_click` for press detection.
- `event` `Button`: event types `single`, `double`, `long`, `power_on`.

Press timing:

| Event | Pattern |
|---|---|
| `single` | short press (≤ 1 s), no second press within 0.3 s, so it arrives about 0.3 s after release. **Also toggles the relay** (delete the `switch.toggle: relay` line to decouple). |
| `double` | two short presses with a gap under 0.3 s |
| `long` | held 1 s or more (fires from the 1 s mark; timing on real hardware **untested**) |
| `power_on` | not a button press: fired once per power-up, only for a client named "Home Assistant", after the connection has been stable for 3 s (HA often reconnects within 0.1 s of first connecting). Not re-sent when HA reconnects. |

`power_on` is lost if HA isn't connected at the moment of power-up; see section 6 for the backup trigger.

---

## 5. Programming

Tools: `esphome` (pipx, `~/bin/esphome`), `esptool` (pipx). Work from `~/Electronics/MCU_DEV/esphome/`.

```bash
cd ~/Electronics/MCU_DEV/esphome
esphome config  esp0X-test.yaml        # validate
esphome compile esp0X-test.yaml
esphome logs    esp0X-test.yaml --device esp0X-test.local
```

**esp01-test: OTA** (no cable, no PGM switch):
```bash
esphome run esp01-test.yaml --device esp01-test.local
```

**esp02-test, and any first flash: USB** (this adapter cannot reset the chip itself):
1. Set the dongle to **PGM** and press **reset**.
2. Flash the built image:
   ```bash
   esptool --port /dev/ttyUSB0 --baud 460800 --before no-reset --after no-reset \
     write-flash -z 0x0 .esphome/build/esp02-test/.pioenvs/esp02-test/firmware.factory.bin
   ```
3. Set the dongle to **RUN** and press **reset**.
4. Check it's on the network: `getent hosts esp02-test.local`.

"No serial data received" means the chip wasn't in the bootloader: press reset again with PGM on, or check CH_PD, power and TX/RX. If the adapter disappears from `/dev/ttyUSB*`, replug it (a loose contact or weak 3.3 V does this).

Read the ID without writing: `esptool --port /dev/ttyUSB0 --before no-reset --after no-reset flash-id`.

**Restore factory flash** (overwrites ESPHome):
```bash
esptool --port /dev/ttyUSB0 --before no-reset --after no-reset write-flash 0 esphome/backup/<backup file>.bin
```
The esp01-test backup is a Tasmota image and may hold the old Wi-Fi credentials; don't share backups.

**Secrets:** `esphome/secrets.yaml` (mode 600) holds the Wi-Fi SSID/password and, per module, `api_key`, `ota_password`, `ap_password` (esp02 uses `*_esp02`). Never share or commit it.

---

## 6. Home Assistant

### Adding a module
Settings → Devices & Services → Add Integration → **ESPHome**, host `esp0X-test.local`, port `6053`, then paste the module's `api_key` from `secrets.yaml`. If HA auto-discovers the device it asks only for the key. Adding by `.local` name survives IP changes (needs mDNS between HA and the module, which works here); discovery otherwise stores the IP. Entity names and automations belong to the config entry, so deleting and re-adding the device means pointing them at the new entities.

### Entities per module

| Entity | Type | Meaning |
|---|---|---|
| `Button` | event | `single`, `double`, `long`, `power_on` (shows unknown until the first event; has no on/off state) |
| `Switch` | binary sensor | raw GPIO3 state: on while the button is held, off when released |
| `Relay` | switch | GPIO0 (inverter and relay module needed, section 3) |
| `LED` | switch | GPIO2 (external LED or relay) |

`Button` and `Switch` come from the same pin: use `Button` for logic that depends on the press pattern, `Switch` only to know whether the button is currently held.

Entity IDs follow the friendly name (esp02-test is `event.esp_02_test_button` and so on); check the actual ID in HA.

### Automation examples

Alarm call when esp02-test powers on (turn on a virtual switch that starts the TV media playback):

```yaml
triggers:
  - trigger: state
    entity_id: event.esp_02_test_button
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'power_on' }}"
actions:
  - action: input_boolean.turn_on
    target:
      entity_id: input_boolean.alarm_call
```

Match `single`, `double` or `long` the same way by changing the compared value. Don't use an `attribute:` trigger on `event_type`: a repeated press of the same type leaves the attribute unchanged and would not fire.

Backup trigger that doesn't depend on the `power_on` event: the device's entities going from `unavailable` to anything else (for example `Switch`):

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.esp_02_test_switch
    from: unavailable
```
This also fires when a Wi-Fi drop ends, so use it as a second trigger and not the only one.

Expect about 10 to 20 s between powering the button and the event: Wi-Fi join (5 to 15 s) plus the 3 s settling delay.

---

## 7. Status

| Item | esp01-test | esp02-test |
|---|---|---|
| Flash, Wi-Fi, HA link by `.local` | tested | tested |
| GPIO1 Wi-Fi status LED | tested | tested |
| `power_on` event in HA | not checked on this module | tested |
| OTA update | tested | n/a (512 KB) |
| GPIO0 pin polarity (HIGH off, LOW on) | pending measurement (bare module) | tested (3.3 V off, 0 V on) |
| GPIO2 `LED` switch polarity | pending measurement | tested (3.3 V off, 0 V on) |
| Button presses `single`/`double`/`long` (GPIO3) | **untested** | **untested** |
| Relay module + inverter | **untested** | **untested** |
| External LED on GPIO2 | **untested** | **untested** |

---

## 8. Troubleshooting

- **Not in HA / not on the network:** check the module's blue LED (lit = Wi-Fi up; 2.4 GHz only), then `getent hosts esp0X-test.local`. If the Wi-Fi is wrong the module opens the fallback AP `esp0X-test Fallback` after about a minute.
- **HA shows "invalid encryption key":** the key in `secrets.yaml` for that module (esp02 uses `api_key_esp02`).
- **After a USB flash nothing happens:** the dongle was left on PGM, or reset wasn't pressed; with PGM on the chip stays in the bootloader.
- **Module won't boot after wiring something to GPIO0/GPIO2:** the pin is being pulled low at power-up; add the 10 kΩ pull-up.
- **No logs on serial:** expected (logging is off to free the UART pins); use `esphome logs ... --device <name>.local`.
- **`power_on` didn't arrive:** HA wasn't connected in time (see section 6), or a different client connected first; the firmware ignores non-HA clients.
