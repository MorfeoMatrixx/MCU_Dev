# MCU_DEV — instructions for Claude Code

Scope: **daily microcontroller work** with the installed toolchain. Docs only — the install scripts live in `~/Linux_RPi/EE_Apps_Installation/` (the single source of truth; don't copy scripts here). Start with `README.md` (which tool for which target) and `Tool-Cheatsheet.md`.

## Rules
- Use the **CLI tools** (arduino-cli, avrdude, esptool, dfu-util, st-flash, openocd, teensy_loader_cli, mpremote, pio). Tools live in `~/bin` and `/usr/bin`; if one is missing, run `~/Linux_RPi/EE_Apps_Installation/mcu-verify.sh` rather than guessing.
- **Serial:** use `serial-capture` (non-interactive). Never run picocom/minicom/Thonny/the IDE unattended — they hang the shell. If a port gives "permission denied", it's group lag (see `Serial-and-REPL.md`); use `sg dialout -c`.
- **Hardware safety (always ask first):** flashing a board, and especially **writing fuses**, needs the user's explicit OK. Before any ISP write: read the signature, then the fuses, and compare with what the doc expects; write only the byte intended. Never set RSTDISBL (hfuse bit 7) or clear SPIEN (bit 5) on AVR — that locks the chip out of ISP.
- **ATtiny85 + USBasp:** follow `ATtiny85-USBasp-Programming.md`. ISP clock must be below ¼ of the chip clock (factory chips: `-B 125kHz`); build for the chip's *current* clock.
- **Digispark USB serial (DigiCDC):** the stock `DigisparkCDC` library wedges the board when output goes unread. It needs the patch `~/Linux_RPi/EE_Apps_Installation/patches/DigiCDC-index-overflow.patch`; apply with `~/Linux_RPi/EE_Apps_Installation/digisparkcdc-setup.sh` (idempotent; `mcu-verify.sh` flags an unpatched library). Keep messages < 32 B. See `Digispark.md` §5.
- Keep arduino-cli healthy: one dead board-index URL breaks every command (`Arduino-CLI-and-Boards.md`). Use exact-name `pkill -x`, never `pkill -f`.
- Ask before downloading files or building third-party code.
- Docs: record what was **actually tested** vs. assumed (the Status columns). When a new chip/board is used for the first time, add a doc from the ATtiny85 template and a row in `README.md`. Superseded material goes to `_archive/` (never delete).
- Sketches live in `~/Arduino/<name>/<name>.ino`; build output in scratch/`--output-dir`, not in the sketch folder.
