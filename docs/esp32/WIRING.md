# Chitty on ESP32-S3 — Breadboard Wiring (first build)

Date: 2026-12-28. For the first breadboard build only.
Board: ESP32-S3 DevKitC-1 N16R8 (WROOM-1U, external antenna).
Breadboard: the 400-point board already in hand (30 rows).
Kiran said: stick to this board first; buy a bigger 830-point
board only if it gets cramped.

Read REDESIGN.md §4 (GPIO map) and §6 (power) first. This file
is the hands-on sequence — follow it in order.

## 0. Before you start — checks

- [ ] External antenna attached to the board's IPEX connector
      (WROOM-1U has no PCB antenna — Wi-Fi barely works without it).
- [ ] USB-C cable is **data-capable, not charge-only** (flashing
      needs data). Test: plug the board into the PC alone — it
      should appear as a serial port.
- [ ] 5 V / 3 A power supply ready (see REDESIGN.md §6). A laptop
      USB port is NOT enough for the finished build.
- [ ] Flashing uses the board's **UART USB port** (marked UART),
      never the native USB port — GPIO19/20 are the amp's I2S
      lines and disable native USB while the amp is connected.
- [ ] No power on while wiring. Wire everything, check it twice,
      then power on.

## 1. Pin table — the whole build on one page

| Module | Module pin | ESP32-S3 pin | Wire colour (suggested) | Notes |
| --- | --- | --- | --- | --- |
| INMP441 mic | VDD | 3V3 | red | **3.3 V only — 5 V damages it** |
| INMP441 mic | GND | GND | black | |
| INMP441 mic | SCK | GPIO 16 | yellow | I2S0 BCLK |
| INMP441 mic | WS | GPIO 18 | green | I2S0 word select |
| INMP441 mic | SD | GPIO 17 | blue | I2S0 data |
| INMP441 mic | L/R | GND | black | GND = left channel (code reads left) |
| MAX98357A amp | VIN | 5V (board 5V pin) | red | 5 V |
| MAX98357A amp | GND | GND | black | |
| MAX98357A amp | BCLK | GPIO 19 | yellow | I2S1 — native USB D−, see §0 |
| MAX98357A amp | LRC | GPIO 20 | green | I2S1 — native USB D+, see §0 |
| MAX98357A amp | DIN | GPIO 21 | blue | I2S1 data |
| MAX98357A amp | SD | GPIO 13 | orange | Shutdown, driven high by code |
| MAX98357A amp | SD pull-up | 10k resistor: SD → 3V3 | — | Keeps amp on during boot |
| MAX98357A amp | GAIN | (unconnected) | — | Floating = 9 dB default |
| MAX98357A amp | OUT+ | speaker + | red | 50 mm 4Ω 5W speaker |
| MAX98357A amp | OUT− | speaker − | black | Never connect OUT to another amp input |
| OLED SSD1306 | VCC | 3V3 | red | Check the module: most 4-pin modules are 3.3–5 V; use 3V3 |
| OLED SSD1306 | GND | GND | black | |
| OLED SSD1306 | SDA | GPIO 8 | blue | I2C, 400 kHz — **verify on first build** (REDESIGN.md §4) |
| OLED SSD1306 | SCL | GPIO 9 | yellow | I2C |
| Servo 1 (pan) | Signal (orange/yellow wire) | GPIO 4 | orange | LEDC PWM 50 Hz |
| Servo 1 (pan) | Power (red wire) | **separate 5 V rail** (not board 5V) | red | See §4 — servos have their own rail |
| Servo 1 (pan) | GND (brown/black wire) | **common GND** | black | Common GND with the board — essential |
| Servo 2 (tilt) | Signal | GPIO 5 | orange | LEDC PWM 50 Hz |
| Servo 2 (tilt) | Power | **separate 5 V rail** | red | See §4 |
| Servo 2 (tilt) | GND | **common GND** | black | |
| Servo 3 | — | not wired in v1 | — | Spare, keep in the parts box |
| Power supply | 5 V / 3 A | board USB-C + servo rail | — | See §4 |

No push button. No mute button. GPIO4/GPIO5 are the servos now.

## 2. Step-by-step — build in this order

### Step 1 — Board on the breadboard

1. Seat the DevKitC-1 across the centre channel of the
   400-point board. It is wide — it will leave only 1–2 rows
   free on each side. That is expected.
2. Note which side is the UART USB port (marked UART) and
   which is the native USB port. You will only ever plug
   into the UART one while the amp is wired.
3. Do not plug in USB yet.

### Step 2 — Power rails (board side only)

1. Jumper board **3V3 → red rail**, **GND → blue rail** on one
   side of the breadboard. These rails feed the mic and OLED.
2. Do NOT put servo power on these rails (see §4).
3. Leave the amp's 5 V for Step 4.

### Step 3 — Microphone (INMP441)

1. Place the INMP441 on the free rows near the board.
2. VDD → 3V3 rail. GND → GND rail. **Double-check VDD is
   3V3, not 5V.**
3. SCK → GPIO 16, WS → GPIO 18, SD → GPIO 17.
4. L/R → GND rail (left channel — the code reads left).
5. Keep mic wires short; keep the mic away from the speaker
   (feedback) — put the mic at one end of the breadboard,
   the speaker off the board entirely.

### Step 4 — Amplifier + speaker (MAX98357A)

1. Place the MAX98357A on free rows.
2. VIN → board **5V pin**. GND → GND rail.
3. BCLK → GPIO 19, LRC → GPIO 20, DIN → GPIO 21.
   **Remember: this disables the native USB port.**
4. SD → GPIO 13, **plus a 10k resistor from SD to the 3V3
   rail** (pull-up — amp stays on during boot).
5. GAIN: leave unconnected (9 dB default).
6. OUT+ / OUT− → the 50 mm speaker wires. The speaker sits
   **off the breadboard** (it is 50 mm wide — it does not fit
   on the 400-point board, and it belongs in the base, not
   the head). Keep speaker wires short and twisted if possible.
7. Do NOT connect OUT+/OUT− to GND or to another input.

### Step 5 — OLED face (SSD1306)

1. Place the OLED where the head will be — for the breadboard
   test, just where you can see it.
2. VCC → 3V3 rail, GND → GND rail.
3. SDA → GPIO 8, SCL → GPIO 9.
4. First-build check: after flashing the face test
   (CODE-PLAN.md §6 step 2), if the display stays dark, the
   I2C address may be 0x3C or 0x3D (check the module) — and if
   it still does not answer, move SDA/SCL to GPIO 10/11 and
   update `config.h`.

### Step 6 — Servos (pan + tilt)

1. **Do not power servos from the breadboard rails or the
   board's 5V pin.** Run a separate pair of wires from the
   5 V / 3 A supply: 5 V → servo red wires, GND → servo
   brown/black wires **and** to a board GND pin (common GND).
   All grounds must be connected together or the servos will
   jitter / not respond.
2. Servo 1 (pan) signal → GPIO 4. Servo 2 (tilt) signal →
   GPIO 5. Servo signal wires are the only servo wires that
   touch the board.
3. Solder a **470 µF electrolytic capacitor across the servo
   5 V/GND, close to the servos** (mind polarity: + to 5 V).
   If you do not have one yet, it is on the still-to-buy list
   (REDESIGN.md §5) — bench-test servos one at a time without
   it, but do not call the build finished until it is fitted.
4. Servo 3 stays in the box (spare).
5. Before powering on, move both servo horns by hand to
   centre — the code centres them at 90° on boot, but a horn
   fitted at an extreme will snap hard on first power.

### Step 7 — Power-on and first checks

1. Check every wire against the table in §1 once more.
   In particular: mic VDD is 3V3; amp VIN is 5V; servo power
   is NOT from the board; all GNDs are common.
2. Plug USB-C into the **UART USB port**. The board should
   power up; the on-board LED should light.
3. Flash over the UART port (`idf.py -p <UART port> flash
   monitor`). Never use the native USB port while the amp
   is wired.
4. Test in the order in CODE-PLAN.md §6: face alone, then
   servos alone, then voice + face + head together.

## 3. Breadboard layout — how it fits on 400 points

The 400-point board has 30 rows. A realistic layout:

- Rows 1–10: ESP32-S3 DevKitC-1 (straddling the centre channel).
- Rows 11–16, left side: INMP441 mic.
- Rows 11–16, right side: MAX98357A amp.
- Rows 17–20: OLED (or off-board on flying leads — the OLED
  is small and its 4 wires reach easily).
- Servo signal wires: flying leads from GPIO4/5 to the servo
  plugs — servos sit off the board, on the bench, until the
  pan-tilt mount is built.
- Speaker: off the board, on the bench.

If rows run out, do not force it: the fallback is the 830-point
MB102 (₹69, REDESIGN.md §5) — move the amp + mic to the second
board and keep the ESP32 on the 400-point. Kiran's call was to
try the 400-point first, and this layout is the attempt.

## 4. Power notes (the short version — full version in REDESIGN.md §6)

- Board + amp: USB-C 5 V, board 5V pin feeds the amp.
- Servos: separate 5 V rail from the same 5 V / 3 A supply,
  common GND, 470 µF cap on the rail.
- Mic: 3V3 only. OLED: 3V3. Servos: 5 V only, never 3V3.
- Laptop USB port: bench test only, servos unplugged. Finished
  build: 5 V / 3 A supply, always.
- If the board reboots when a servo moves or speech gets loud:
  power is the problem, not code. Check the separate servo
  rail, the capacitor, and the supply rating — in that order.

## 5. Troubleshooting (first-build symptoms)

| Symptom | Likely cause / fix |
| --- | --- |
| Board not seen by PC / flash fails | Wrong USB port — use the UART port, not native USB; or charge-only USB-C cable — swap for a data cable |
| LED never lights | RGB LED may be on GPIO38, not GPIO48 (v1.1 boards) — change `LED_GPIO` in `config.h` to 38 |
| Mic records silence | INMP441 L/R must be GND; check SCK/WS/SD wiring; VDD must be 3V3 |
| Speaker silent, TTS log says ok | Amp SD (GPIO13) must be high — check the 10k pull-up; VIN must be 5 V; check OUT+/OUT− |
| OLED dark | I2C address 0x3C vs 0x3D; SDA/SCL swapped; try GPIO10/11 if 8/9 does not answer |
| Servo jitters / does not move | No common GND; servo powered from board 5V instead of the separate rail; signal wire on the wrong GPIO |
| Board reboots when servo moves | Servo stall current dipping the rail — fit the 470 µF cap, use the separate rail, use the 5 V / 3 A supply |
| Wi-Fi connects to nothing / weak RSSI | External antenna not attached (WROOM-1U, no PCB antenna) |
| Brownout on loud speech | USB port can't supply amp peaks — use the 5 V / 3 A supply, keep speaker wires short |
| Wake word never fires | Say "Hi ESP", not "Hey Chitti" — no real "Hey Chitti" model exists yet (REDESIGN.md §2) |
