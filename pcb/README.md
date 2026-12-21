# Companion Robot HAT — PCB for Raspberry Pi Zero 2 W

A Pi Zero **pHAT-style** board (65 × 30 mm, 2-layer) that connects every
peripheral of the compact desktop companion robot to the Pi cleanly — no
breadboard mess. One USB-C in, one 40-pin header onto the Pi, and headers
for the OLED, servos, I2S amp, button, LEDs and expansion.

> **Status — read this first.**
> KiCad is **not installed on this machine**, so this design was
> **hand-authored** (Python-generated KiCad 8 s-expressions) and:
> - **ERC has NOT been run. DRC has NOT been run. No Gerbers were
>   generated** (there is no KiCad here to export them).
> - The `.kicad_sch` / `.kicad_pcb` files are **balanced s-expressions**
>   (checked: 2,686/2,686 and 2,051/2,051 parens) and **netlist-checked**
>   (121 connections, 40 nets, 30 components, no pin assigned to a
>   non-existent net), and a footprint-overlap check on the final
>   placement found **no top-side collisions and no mounting-hole
>   intrusions**.
> - That is **not** a substitute for KiCad ERC/DRC. **Open the project
>   in KiCad, run ERC then DRC, verify every footprint against the
>   real part you buy, fix what it flags, and only then export Gerbers
>   and order.** Do not order from these files as-is.
> - The human-readable `schematic.pdf` / `pcb-layout.pdf` in this folder
>   are the authoritative review documents; the KiCad files are the
>   starting point for the KiCad pass.

## Files in this folder

| File | What it is |
|---|---|
| `companion-robot-hat.kicad_pro` | KiCad project file |
| `companion-robot-hat.kicad_sch` | Schematic (hand-authored KiCad 8 format) |
| `companion-robot-hat.kicad_pcb` | PCB layout (hand-authored KiCad 8 format) |
| `schematic.pdf` / `schematic.png` | Human-readable schematic |
| `pcb-layout.pdf` / `pcb-layout.png` | Human-readable top-view layout |
| `companion-robot-hat.net` | KiCad-style netlist (s-expression) |
| `netlist.csv` | Net → ref → pin, one row per connection (121 rows) |
| `BOM.csv` | Bill of materials with approx. India prices |
| `README.md` | This file |

## Board

- **Size:** 65 × 30 mm (Pi Zero pHAT footprint), 1.6 mm, **2-layer**
- **Copper:** signal 0.5 mm, power 1.0 mm, clearance 0.2 mm (JLCPCB
  6/6 mil capable — this design is well inside that)
- **Top (F.Cu):** signal + power tracks. **Bottom (B.Cu):** GND pour
- **Mounting holes:** 4× M2.5 at Pi Zero positions (3.5, 3.5),
  (61.5, 3.5), (3.5, 26.5), (61.5, 26.5) mm
- **Fab (JLCPCB-friendly):** 2-layer, 1.6 mm, 1 oz copper, HASL or
  ENIG, green solder mask, white silkscreen. 5 pcs ≈ ₹350–600
  including shipping to India (estimate — check JLCPCB at order time).
  No impedance control, no blind/buried vias, no castellations.

## Pin table — Pi header J1 (40-pin female, to Pi Zero 2 W)

BCM numbering. Matches `../pi/config.py`.

| Pin | Name | Net | Goes to |
|---|---|---|---|
| 1 | 3V3 | 3V3 | OLED VCC, pull-ups, LEDs (supplied **by** the Pi) |
| 2, 4 | 5V | 5V_PI | Pi 5V in, from HAT via F1 + D1 |
| 3 | GPIO2 | SDA | OLED SDA, I2C expansion J10 |
| 5 | GPIO3 | SCL | OLED SCL, I2C expansion J10 |
| 6, 9, 14, 20, 25, 30, 34, 39 | GND | GND | Common ground |
| 7 | GPIO4 | GPIO4 | Spare J9 |
| 11 | GPIO17 | BTN | Push-to-talk button SW1, active low |
| 12 | GPIO18 | I2S_BCLK | MAX98357 BCLK (PCM_CLK) |
| 13 | GPIO27 | GPIO27 | Spare J9 |
| 15 | GPIO22 | GPIO22 | Spare J9 |
| 16 | GPIO23 | GPIO23 | Spare J9 |
| 18 | GPIO24 | GPIO24 | Spare J9 |
| 22 | GPIO25 | GPIO25 | Spare J9 |
| 29 | GPIO5 | GPIO5 | Spare J9 |
| 31 | GPIO6 | GPIO6 | Spare J9 |
| 32 | GPIO12 | PWM_PAN | Pan servo, **hardware PWM0** |
| 33 | GPIO13 | PWM_TILT | Tilt servo, **hardware PWM1** |
| 35 | GPIO19 | I2S_LRCLK | MAX98357 LRCLK (PCM_FS) |
| 36 | GPIO16 | LED_LISTEN | Listening LED (blue) |
| 37 | GPIO26 | AMP_SD | MAX98357 shutdown (high = on) |
| 38 | GPIO20 | GPIO20 | Spare (header only, not on J9) |
| 40 | GPIO21 | I2S_DIN | MAX98357 DIN (PCM_DOUT) |
| 8, 10, 19, 21, 23, 24, 26 | GPIO14/15/10/9/11/8/7 | — | UART/SPI, header only, unused |
| 27, 28 | GPIO0/1 | — | **ID_SD / ID_SC — reserved, do not use** |

## Pin-conflict check (verified against the Pi Zero 2 W GPIO map)

- **OK — PWM vs I2S:** GPIO12/13 are hardware PWM0/1 (ALT0) for the
  servos; GPIO18/19 are PCM_CLK/PCM_FS (ALT0) for I2S. They share the
  PWM *channel names* (PWM0 can also be GPIO18, PWM1 can also be
  GPIO19) but the functions used here are different alt-functions on
  different pins, so there is no conflict. Do **not** also enable PWM
  on GPIO18/19 in software.
- **OK — I2C:** GPIO2/3 are I2C1, used only by the OLED (and J10).
- **OK — button/LED/amp:** GPIO17 (button), GPIO16 (LED), GPIO26
  (amp SD) are plain GPIO with no alt-function clash.
- **OK — I2S DIN:** GPIO21 is PCM_DOUT, used only for the amp.
- **No pin is used by two peripherals.**

## Connectors on the board

| Ref | Connector | Wiring |
|---|---|---|
| J1 | 40-pin female header, 2×20, 2.54 mm | Onto the Pi Zero 2 W (use a stacking header if you want access to the pins above the HAT) |
| J2 | USB-C receptacle, 16p | 5 V / 3 A in. VBUS + GND only; CC1/CC2 each 5.1 kΩ to GND (R7/R8). **This is the only power input in normal use.** |
| J3 | Screw terminal, 2P, 5.08 mm | Optional external 5 V servo supply in (see servo power) |
| JP1 | Jumper, 1×3 | Servo source: **1–2 = servo rail from USB-C 5V_SYS (normal)**, 2–3 = from Pi 5V (bench only, no load) |
| J4 | 3-pin header | Pan servo SG90: pin1 signal (orange), pin2 5V_SERVO (red), pin3 GND (brown) |
| J5 | 3-pin header | Tilt servo SG90, same pinout as J4 |
| J6 | 4-pin header | OLED SSD1306: pin1 3V3, pin2 GND, pin3 SDA, pin4 SCL |
| J7 | 6-pin header | MAX98357A module: pin1 5V_SYS, pin2 GND, pin3 BCLK, pin4 LRCLK, pin5 DIN, pin6 SD |
| J8 | Screw terminal, 2P, 5.08 mm | Speaker out (see audio note below) |
| J9 | 10-pin header | Spare GPIO: 3V3, GND, GPIO4, GPIO5, GPIO6, GPIO22, GPIO23, GPIO24, GPIO25, GPIO27 |
| J10 | 4-pin header | I2C expansion: 3V3, GND, SDA, SCL |
| SW1 | Tactile 6×6 mm | Push-to-talk: GPIO17 → GND, active low |
| LED1 | Green 0805 | Power (3V3, R4 1 kΩ) |
| LED2 | Blue 0805 | Listening (GPIO16, R5 330 Ω) |

### Not on this PCB (by design)

- **USB mic** — USB, plugs into the Pi's USB-OTG port (via hub).
- **Pi Camera Module 3** — CSI ribbon, direct to the Pi's camera port.
  Keep the ribbon slack so the tilt servo doesn't tug it.

## Power

```
USB-C 5V/3A (J2)
   │  CC 5.1k (R7/R8) to GND
   ▼
[F1 polyfuse 2.5A hold / 5A trip]
   ▼
5V_SYS ──[C4 100uF]── GND      D2 SMAJ5.0A TVS, 5V_SYS–GND (bottom side, DNP)
   │
   ├──[D1 SS34 Schottky]──► 5V_PI ──► Pi pins 2, 4
   │
   ├──► J7 pin1 (MAX98357 VIN)
   │
   └──[JP1 1-2]──► 5V_SERVO ──[C1 470uF + C2/C3 100nF]── GND ──► J4/J5 pin2
                  (or J3 external 5V in, with JP1 removed)
```

**3V3 is supplied by the Pi** (pins 1, 17). This HAT does not generate
3.3 V. OLED, pull-ups and LEDs run from the Pi's 3V3 rail (max ~50 mA
from the Pi's regulator for external loads — the OLED draws ~20 mA,
fine).

### Power budget (5 V rail)

| Load | Typical | Peak |
|---|---|---|
| Pi Zero 2 W (load, Wi-Fi + camera) | 0.6 A | 1.0 A |
| Pi Camera Module 3 | 0.15 A | 0.25 A |
| OLED SSD1306 | 0.02 A | 0.02 A |
| MAX98357 + 3 W / 4 Ω speaker | 0.2 A | 0.75 A (loud) |
| SG90 pan + tilt, moving | 0.3–0.5 A | 1.3 A (both stalled) |
| USB mic | 0.05 A | 0.05 A |
| **Total, typical** | **~1.5 A** | — |
| **Total, worst case** | — | **~2.7 A** |

A 5 V / 3 A supply is the right size. Typical use is ~1.5 A.

### ⚠️ Two power warnings — read before you build

1. **Schottky drop (D1).** The SS34 drops ~0.4 V at 2 A, and the
   polyfuse ~0.1 V, so at full load the Pi can see ~4.5 V — below the
   Pi's 4.75 V minimum, which can trigger low-voltage warnings /
   throttling. Mitigations, in order: (a) use a **5.2 V supply**
   (official Pi supplies are 5.1 V, which helps); (b) fit a **0 Ω link
   across D1** (loses reverse-polarity protection — only do this with
   a known-good supply and correct USB-C wiring); (c) in v1.1 replace
   D1 with a P-channel MOSFET ideal-diode circuit (~0.05 V drop).
   **Do not ignore this** — if the Pi shows the lightning-bolt /
   under-voltage warning under load, D1 is the first suspect.
2. **Servo stall current.** Two stalled SG90s draw 1.3 A on top of
   everything else. The 2.5 A-hold polyfuse can trip if both servos
   stall *while* the speaker is loud. The software already clamps
   servo travel to ±60° pan / ±30° tilt — keep that clamp. If the
   fuse trips in use, feed the servos from **J3 with a separate 5 V
   supply** (remove JP1) instead of from USB-C.

### Servo power — the rule

**Never power both servos from the Pi's 5 V GPIO pin.** The servo rail
(5V_SERVO) is separate from the Pi rail; only GND is common. JP1
selects the servo source: 1–2 (USB-C) is normal. Position 2–3 (Pi 5V)
is for bench-testing **one** servo with no load only.

## Audio note — speaker terminal J8

J8 is a **breakout, not traced to J7** on this PCB revision. The
MAX98357 is a *module*, not an on-board chip, so its speaker output
lives on the module. To use J8: run short wires from the module's
**OUT+ / OUT−** to J8, then the 3 W 4 Ω speaker to J8. (v1.1: put the
MAX98357 IC on the board and route OUT± to J8 directly.)

## I2C pull-ups R1/R2 — do not fit

R1/R2 (4.7 kΩ, SDA/SCL → 3V3) are marked **DNP**. The Pi Zero 2 W
already has 1.8 kΩ pull-ups on GPIO2/3. Fit R1/R2 only if I2C is
flaky with a long OLED cable — and then check the bus with a scope,
don't just add resistors.

## BOM

See `BOM.csv`. Summary (approx. India prices, Dec 2026, estimates):

- HAT parts (headers, fuse, diode, caps, resistors, LEDs, button,
  terminals): **~₹361**
- PCB, 5 pcs from JLCPCB: **~₹350** (≈ ₹70 per board)
- **Per HAT: ~₹431** (parts + one PCB from a 5-pack)

That excludes the Pi, OLED, servos, amp module, speaker and camera —
those are in the main project's parts list (`../README.md`, total
~₹6,000–9,000 with camera).

## Assembly — NOT a wiring-only step (optional HAT)

> **Kiran does wiring only — no soldering.** This HAT is optional:
> the robot works exactly the same with Dupont/breadboard wiring
> (see the main README "Assembly — wiring only"). **Do not solder
> this board yourself.** If you want the HAT, order it **assembled**
> (JLCPCB / PCBWay assembly service, or a local assembler) with the
> parts from `BOM.csv` — you then only plug the Pi, OLED, servos and
> amp onto the finished board's headers, same as the wiring build.
> The steps below are for the assembler, not for you.

1. Solder the **40-pin female header J1** first (or a stacking
   header), then the small SMD parts (0805 resistors/caps, LEDs),
   then THT parts (terminals, servo/OLED/amp headers, button, C1/C4).
2. D2 (TVS) is on the **bottom side** — fit it before mounting the
   board, or leave it out (DNP, optional).
3. Do **not** fit R1/R2 (see above).
4. Set **JP1 to 1–2** (servo from USB-C) before first power-on.
5. Fit the HAT onto the Pi (pins 1–40 aligned — pin 1 is the square
   pad / 3V3 end). Use M2.5 standoffs in the mounting holes.

## Before you power it on — checklist

1. **Visual:** no solder bridges, especially on J1 (40 pins, 2.54 mm)
   and J2 (USB-C). Check D1 orientation: the band (cathode) faces
   the Pi / 5V_PI side.
2. **Continuity (power off, Pi NOT fitted):** 5V_SYS → GND must be
   **open** (not a short). 5V_SERVO → GND must be open. 3V3 → GND
   must be open.
3. **Fuse + diode:** 5V_IN (J2 VBUS) → 5V_SYS should read ~a few Ω
   through F1, not 0 Ω and not open. 5V_SYS → 5V_PI through D1
   should conduct one way only (diode test).
4. **Servo jumper:** JP1 is on **1–2**. If it is on 2–3, servos are
   powered from the Pi — move it before connecting servos.
5. **No servos / OLED / amp connected yet:** power the HAT + Pi from
   USB-C, check the Pi boots and LED1 (green) lights. Measure 5V_PI
   at J1 pins 2/4 — expect 4.9–5.2 V with a 5.1 V supply (see the
   Schottky warning above if it reads ~4.5 V under load).
6. **One peripheral at a time:** OLED first (`python3 pi/face.py`),
   then one servo (`python3 pi/servos.py --test`), then the amp,
   then the second servo. Do not connect everything at once for the
   first power-on.

## What still needs checking before ordering

- [ ] Open in KiCad, run **ERC** — fix any unconnected / conflicting pins.
- [ ] Open in KiCad, run **DRC** — fix clearance / track-width errors.
- [ ] Verify **every footprint** against the real part (especially J2
  USB-C — receptacle footprints vary by manufacturer; check the
  GCT USB4085 drawing vs. the part you buy).
- [ ] Check the **USB-C CC resistors** (R7/R8 5.1 kΩ) match your
  receptacle's CC pins; some 16-pin receptacles need the CC pins
  routed differently.
- [ ] Confirm the **J1 header height** clears the Pi Zero's camera
  connector and USB ports when the HAT sits on top; use a stacking
  header if it doesn't.
- [ ] Export **Gerbers** from KiCad (not included here) and inspect
  them in a Gerber viewer before uploading to JLCPCB.
- [ ] Decide the D1 question (see power warning 1) — 5.2 V supply,
  0 Ω link, or v1.1 ideal diode.

## v1.1 ideas (not in this revision)

- MAX98357 IC on-board, OUT± routed to J8 (no module wires).
- P-channel MOSFET ideal diode instead of D1 (no 0.4 V drop).
- 3 A-hold polyfuse, or a separate servo fuse.
- A small 5 V → 3.3 V regulator on the HAT so the OLED/expansion
  don't load the Pi's 3V3 regulator.
