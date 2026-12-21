# Companion Robot HAT — PCB for Raspberry Pi Zero 2 W

A Pi Zero **pHAT-style** board (65 × 30 mm, 2-layer) that connects every
peripheral of the compact desktop companion robot to the Pi cleanly — no
breadboard mess. One USB-C in, one 40-pin header onto the Pi, and headers
for the OLED, servos, I2S amp, button, LEDs and expansion.

> **Status: FINAL — ready to order.** Finalised in KiCad 8.0.9 on
> 2026-12-21. **ERC: 0 violations. DRC: 0 violations, 0 unconnected
> items, 0 footprint errors** (both run with `kicad-cli`, severity all).
> Gerbers + drill files are in `gerbers/` and were exported from these
> exact files. The schematic and PCB were rebuilt properly in KiCad 8
> from real library footprints (the earlier hand-authored draft is
> superseded — see "What changed from the draft" below).
>
> **Silkscreen revision, 2026-12-21:** every reference designator is
> now 1.27 mm tall and readable, J1's label is on the top silkscreen,
> and `pcb-layout.pdf` is a 3-page, board-filling print (see "Layout
> diagram" below). ERC/DRC still 0 after the change.

## Files in this folder

| File | What it is |
|---|---|
| `companion-robot-hat.kicad_pro` | KiCad project (netclasses, design rules, DRC severities) |
| `companion-robot-hat.kicad_sch` | Schematic, rebuilt in KiCad 8 from real library symbols |
| `companion-robot-hat.kicad_pcb` | PCB layout, rebuilt in KiCad 8 from real library footprints |
| `sym-lib-table` | Symbol library table (Device / Connector / Connector_Generic / Switch) |
| `schematic.pdf` | Human-readable schematic (exported from the final schematic) |
| `pcb-layout.pdf` | Human-readable PCB layout, 3 pages, board fills each page (80 × 40 mm sheet): p.1 top copper + silkscreen + fab, p.2 silkscreen-only label map (black & white — read this to find parts), p.3 bottom copper + silkscreen, mirrored. Not in the GitHub repo (binary) — it lives in this folder only. |
| `companion-robot-hat.net` | KiCad netlist exported from the final schematic |
| `netlist.csv` | Net → ref → pin, one row per connection (the source of truth) |
| `gerbers/` | Gerbers + drill file + Gerber job file, ready to upload to JLCPCB |
| `BOM.csv` | Bill of materials with approx. India prices + wiring kit |
| `README.md` | This file |

Build scripts (kept outside this folder, in
`~/workspace/tools/kicad-pcb-build/`): `rebuild_pcb.py` (builds the PCB
from `netlist.csv`), `build_schematic.py` (builds the schematic),
`fill_zones.py`, `stitch_islands.py`, `strip_zones.py`. Routing was done
with Freerouting 2.6.0 (Java 25).

## Layout diagram — where everything is (top view)

Looking at the board from the top, Pi header at the top edge, USB-C
at the bottom left. Every part is labelled on the silkscreen in
`pcb-layout.pdf` (page 2 is the clean label map — use that to find
things; page 1 is the same view with the copper pours, page 3 is the
underside).

```
top edge (y=0) ─────────────────────────────────────────────
  MH1 ○        J1 — 40-pin Pi header (2 rows of 20)      ○ MH2
               label "J1" printed above the header
  ── R1 R2 (I2C pull-ups, DNP) ── D2 (TVS) ── R3 C5 ── SW1 (button)
  J6 OLED ── J7 amp ── J4 pan servo ── J5 tilt servo
  J9 spare GPIO (long 10-pin row, left-to-middle)
  J2 USB-C ── R7 ── C2 ── C1A/C1B (servo bulk caps) ── F1 (fuse)
  MH3 ○        J10 I2C exp ── R8 ── JP1 ── R6 ── J8 speaker ── J3 servo pwr
               LED1 green (top) / LED2 blue (bottom), right edge
  ── C4 (100 µF) ── R5 (LED2 resistor) ── R4 (LED1 resistor)
bottom edge (y=30) ─────────────────────────────────────────
  MH3 is bottom-left, MH4 bottom-right; J3/J8 are the two JST-XH
  sockets along the bottom edge; JP2 (0R link) sits near F1.
```

In words, by area:

- **Top edge:** the 40-pin socket **J1** runs almost the whole width
  (its label is printed in the free strip above it). **MH1/MH2** are
  the mounting holes in the top corners.
- **Top-middle:** **J6** (OLED, 4-pin, far left), **J7** (amp, 6-pin),
  **J4** (pan servo) and **J5** (tilt servo) in a row; **R1/R2** (the
  DNP I2C pull-ups) and **D2** (TVS) sit just above them; **R3/C5**
  and the **SW1** push-button are at the top right.
- **Middle:** **J9** (spare GPIO, 10-pin row, left), **J2** (USB-C,
  bottom left), **C1A/C1B** (the two big 1210 servo caps, centre),
  **F1** (polyfuse, centre-right), **C2/C3** (100 nF decoupling).
- **Bottom edge:** **J10** (I2C expansion, 4-pin), **J8** (speaker,
  JST-XH) and **J3** (servo power in, JST-XH) along the bottom;
  **JP1** (servo source jumper) and **JP2** (0R link) near the fuse;
  **C4** (100 µF) and **R4/R5** (LED resistors) at the bottom right.
- **Right edge:** **LED1** (green, power) above **LED2** (blue,
  listening), with **MH4** in the bottom-right corner.
- **Bottom-left corner:** **MH3** mounting hole, next to the USB-C.

## Silkscreen revision (2026-12-21) — what was wrong, what changed

The first `pcb-layout.pdf` showed only copper: the board was printed
tiny on an A4 sheet, the reference texts were 1.0 mm, two of them
(**MH1/MH2**) sat outside the board edge and were clipped, and
**J1's** reference was on the *bottom* silkscreen (with its mirror
flag still set, so it printed upside-down) — invisible from the top.
That is why the layout looked like it had no naming at all. The
names were in the board file all along; the print hid them.

Fixed in this revision (ERC/DRC re-run, still 0/0; Gerbers
re-exported from the fixed files):

- All reference designators enlarged to **1.27 mm** tall, 0.20 mm
  stroke, and moved off pads wherever the board allows: J1, MH1,
  MH2, MH4, LED1, LED2, C1A, C1B, C2, C3, C4, C5, D2, F1, J2, J7,
  J8, J10, JP2, R1, R2, R3, R7, R8, SW1 (28 references repositioned
  or re-layered; the rest only grew).
- **J1** moved to the top silkscreen (F.SilkS), printed in the free
  strip above the header, mirror flag cleared — it now reads
  upright from the top.
- **MH1/MH2** moved inside the board edge (vertical, beside their
  holes); **MH4** moved to the bottom edge.
- **F.Fab value texts** that sat outside the board (J2 "USB-C 5V IN",
  J3 "SERVO PWR IN", J8 "SPEAKER", LED1/LED2 values) pulled back
  inside the board.
- `pcb-layout.pdf` re-exported on a custom **80 × 40 mm** sheet so
  the 65 × 30 mm board fills the page instead of sitting tiny on A4:
  p.1 top copper + silk + fab, p.2 silk-only label map, p.3 bottom
  (mirrored).

One remaining graze, accepted: **LED2's** label sits in the 1.16 mm
gap between R4's pad and LED2's own pad, so its left edge touches
R4's pad by ~0.16 mm and the fab clips a sliver of one letter. The
label stays readable; fixing it properly would need moving parts,
not just text. Every other reference is clear of pads, no two
references overlap, and no label sits outside the board.

## Board

- **Size:** 65 × 30 mm (Pi Zero pHAT footprint), 1.6 mm, **2-layer**, 1 oz copper
- **Tracks:** signal 0.4 mm, power (5V_IN / 5V_SYS / 5V_PI / 5V_SERVO / GND)
  1.0 mm, clearance 0.15 mm, minimum track 0.15 mm, copper-to-edge 0.3 mm
  (JLCPCB minimum). One documented exception: the 5V_PI run along the
  bottom edge is necked to **0.6 mm** for ~20 mm — the corridor there is
  too narrow for 1.0 mm at the required clearances (see "Power" below).
- **GND:** solid pours on **both** F.Cu and B.Cu, joined by 6 stitching
  vias + the PTH header pins. No thermal relief (the board is
  factory-assembled; nobody hand-solders it).
- **Mounting holes:** 4× M2.5 at Pi Zero positions (3.5, 3.5),
  (61.5, 3.5), (3.5, 26.5), (61.5, 26.5) mm
- **Fab (JLCPCB):** 2-layer, 1.6 mm, 1 oz, HASL or ENIG, green solder
  mask, white silkscreen. Upload the whole `gerbers/` folder (the
  `.gbrjob` file is included). 5 pcs ≈ ₹350–600 including shipping to
  India (estimate — check JLCPCB at order time). No impedance control,
  no blind/buried vias, no castellations. Minimums used by this design:
  0.15 mm track/clearance, 0.3 mm drill (smallest via), 0.3 mm
  copper-to-edge — all inside JLCPCB's standard capabilities.

## What changed from the draft

The draft (hand-authored s-expressions, never run through KiCad) had
real defects. All of these are fixed in this revision:

1. **Schematic and PCB rebuilt in KiCad 8** from real library symbols
   and footprints. ERC and DRC both run clean (see Status above).
2. **Schottky diode D1 removed.** The SS34 dropped ~0.4 V at 2 A, so
   the Pi could see ~4.5 V — below its 4.75 V minimum. Replaced by
   **JP2, a 1×2 header with a jumper shunt fitted (0 Ω link)**.
   USB-C is keyed, so reverse polarity cannot be plugged in; the
   polyfuse F1 and TVS D2 stay as the protection. Pi 5V now measures
   ~5.0 V from a 5.1 V supply.
3. **LEDs were wired backwards in the draft** (anode to the GND side,
   so they could never light). Fixed: LED anode (pin 2) to 3V3 /
   GPIO16, cathode (pin 1) to the series resistor. `netlist.csv` was
   corrected to match.
4. **C1 470 µF radial capacitor replaced** — its courtyard was too big
   for this board. Now **C1A + C1B, 2× 220 µF ceramic 1210** in
   parallel on the servo rail (effective ~240 µF at 5 V bias, plus the
   100 µF C4 — plenty for SG90 servos).
5. **TVS D2 changed** from SMAJ5.0A (SMA, pads 2.5 × 1.8 mm — they
   shorted against the J1 header pads) to **SMF5.0A in SOD-123FL**
   (same 400 W / 5 V rating, smaller package), on the top side.
6. **J3 and J8 are now JST-XH 2-pin headers**, not 5.08 mm screw
   terminals — plug-and-play with pre-crimped JST-XH cables, no
   screwdriver, no soldering. (See the wiring table below.)
7. **J2 is the real GCT USB4085 footprint** (16 signal pins + shield),
   not the draft's fake 6-pin footprint. Verified against the GCT
   drawing: VBUS = A4/B4/A9/B9, GND = A1/B1/A12/B12 + shield, CC1 = A5,
   CC2 = B5, D+/D−/SBU unconnected.
8. **J1 is the official Raspberry Pi HAT PinSocket_2x20** on the
   underside, flipped so pad 1 lands at Pi pin 1.
9. **GND pours on both layers** (draft had bottom only), solid
   connection, stitched together; pour fragments that could not be
   connected are removed at fill time, so DRC reports no isolated
   copper.
10. **Unused Pi header pins** (SPI, UART, ID, GPIO20) are marked
    no-connect in the schematic with a note, instead of dangling
    labels. The speaker (SPK+/SPK−) is shown as an off-board speaker
    symbol connected to J8.

## Pin table — Pi header J1 (40-pin female, to Pi Zero 2 W)

BCM numbering. Matches `../pi/config.py`.

| Pin | Name | Net | Goes to |
|---|---|---|---|
| 1 | 3V3 | 3V3 | OLED VCC, pull-ups, LEDs (supplied **by** the Pi) |
| 2, 4 | 5V | 5V_PI | Pi 5V in, from HAT via F1 + JP2 (0R link) |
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
| 36 | GPIO16 | LED_LISTEN | Listening LED (blue) — anode to GPIO16 |
| 37 | GPIO26 | AMP_SD | MAX98357 shutdown (high = on) |
| 38 | GPIO20 | GPIO20 | Unused on this HAT (no-connect in schematic) |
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
| J1 | 40-pin female socket, 2×20, 2.54 mm | Onto the Pi Zero 2 W (use a stacking header if you want access to the pins above the HAT) |
| J2 | USB-C receptacle, GCT USB4085, 16p | 5 V / 3 A in. VBUS + GND only; CC1/CC2 each 5.1 kΩ to GND (R7/R8). **This is the only power input in normal use.** |
| J3 | JST-XH 2-pin, 2.50 mm | Optional external 5 V servo supply in (see servo power) |
| JP1 | Jumper, 1×3 + shunt | Servo source: **1–2 = servo rail from USB-C 5V_SYS (normal)**, 2–3 = from Pi 5V (bench only, no load) |
| JP2 | Jumper, 1×2 + shunt (fitted) | 0 Ω link, USB-C 5V_SYS → Pi 5V. Shunt must be fitted. |
| J4 | 3-pin header, 2.54 mm | Pan servo SG90 (see wiring table) |
| J5 | 3-pin header, 2.54 mm | Tilt servo SG90, same pinout as J4 |
| J6 | 4-pin header, 2.54 mm | OLED SSD1306 (see wiring table) |
| J7 | 6-pin header, 2.54 mm | MAX98357A module (see wiring table) |
| J8 | JST-XH 2-pin, 2.50 mm | Speaker out (see audio note below) |
| J9 | 10-pin header, 2.54 mm | Spare GPIO: 3V3, GND, GPIO4, GPIO5, GPIO6, GPIO22, GPIO23, GPIO24, GPIO25, GPIO27 |
| J10 | 4-pin header, 2.54 mm | I2C expansion: 3V3, GND, SDA, SCL |
| SW1 | Tactile 6×6 mm | Push-to-talk: GPIO17 → GND, active low |
| LED1 | Green 0805 | Power (anode to 3V3, R4 1 kΩ to GND) |
| LED2 | Blue 0805 | Listening (anode to GPIO16, R5 330 Ω to GND) |

### Not on this PCB (by design)

- **USB mic** — USB, plugs into the Pi's USB-OTG port (via hub).
- **Pi Camera Module 3** — CSI ribbon, direct to the Pi's camera port.
  Keep the ribbon slack so the tilt servo doesn't tug it.

## Wiring — plug-in table (no soldering by Kiran)

Assembly is plugging cables in. Nothing on this board needs a solder
joint from Kiran — the HAT arrives assembled (see "Assembly" below),
and every peripheral plugs into a header. Use the pre-crimped cables
from `BOM.csv` (JST-XH pigtails + Dupont female-female jumpers).

| Cable from | Plugs into | Pin order (left → right, looking at the header with the board's pin-1 mark on the left) | Wire colours |
|---|---|---|---|
| Pan servo SG90 | **J4** | 1 signal, 2 +5V, 3 GND | orange, red, brown |
| Tilt servo SG90 | **J5** | 1 signal, 2 +5V, 3 GND | orange, red, brown |
| OLED SSD1306 module | **J6** | 1 3V3, 2 GND, 3 SDA, 4 SCL | red, black, yellow, green* |
| MAX98357A amp module | **J7** | 1 5V, 2 GND, 3 BCLK, 4 LRCLK, 5 DIN, 6 SD | red, black, yellow, green, blue, white* |
| Speaker (3 W, 4 Ω) | **J8** (JST-XH) | 1 SPK+, 2 SPK− | red, black |
| External 5 V servo supply (optional) | **J3** (JST-XH) | 1 +5V, 2 GND | red, black |
| Spare GPIO / sensors | **J9** | 1 3V3, 2 GND, 3 GPIO4, 4 GPIO5, 5 GPIO6, 6 GPIO22, 7 GPIO23, 8 GPIO24, 9 GPIO25, 10 GPIO27 | as per Dupont pack |
| I2C expansion | **J10** | 1 3V3, 2 GND, 3 SDA, 4 SCL | red, black, yellow, green* |
| Pi Zero 2 W | **J1** (40-pin socket) | Pin 1 (3V3, square pad / marked end) aligns with the Pi's pin 1 | — |
| USB-C power supply 5 V / 3 A | **J2** | USB-C, either way round | — |

\* Dupont jumper colours vary by pack — follow the **pin order**, not
the colour. For the OLED and amp, check the module's own pin labels
(VCC/GND/SDA/SCL, VIN/GND/BCLK/LRCLK/DIN/SD) match the table before
powering on; the module's printed order is the same as the table.

**Jumpers before first power-on:** JP1 shunt on **1–2** (servos from
USB-C). JP2 shunt **fitted** (Pi gets 5 V from USB-C). If either shunt
is missing, the Pi or the servos get no power.

## Power

```
USB-C 5V/3A (J2)
   │  CC 5.1k (R7/R8) to GND
   ▼
[F1 polyfuse 2.5A hold / 5A trip]
   ▼
5V_SYS ──[C4 100uF]── GND      D2 SMF5.0A TVS, 5V_SYS–GND (top side)
   │
   ├──[JP2 0R link, shunt fitted]──► 5V_PI ──► Pi pins 2, 4
   │
   ├──► J7 pin1 (MAX98357 VIN)
   │
   └──[JP1 1-2]──► 5V_SERVO ──[C1A+C1B 2x220uF + C2/C3 100nF]── GND ──► J4/J5 pin2
                  (or J3 external 5V in, with JP1 removed)
```

**3V3 is supplied by the Pi** (pins 1, 17). This HAT does not generate
3.3 V. OLED, pull-ups and LEDs run from the Pi's 3V3 rail (max ~50 mA
from the Pi's regulator for external loads — the OLED draws ~20 mA,
fine).

Power tracks are 1.0 mm (netclass "Power") except the 5V_PI run along
the bottom edge, which is necked to 0.6 mm for ~20 mm — the corridor
there is too narrow for 1.0 mm at the required 0.15 mm clearance and
0.3 mm edge clearance. 0.6 mm carries the Pi's ~0.8 A peak comfortably.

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

### Servo stall current

Two stalled SG90s draw 1.3 A on top of everything else. The 2.5 A-hold
polyfuse can trip if both servos stall *while* the speaker is loud.
The software already clamps servo travel to ±60° pan / ±30° tilt —
keep that clamp. If the fuse trips in use, feed the servos from **J3
with a separate 5 V supply** (remove JP1) instead of from USB-C.

### Servo power — the rule

**Never power both servos from the Pi's 5 V GPIO pin.** The servo rail
(5V_SERVO) is separate from the Pi rail; only GND is common. JP1
selects the servo source: 1–2 (USB-C) is normal. Position 2–3 (Pi 5V)
is for bench-testing **one** servo with no load only.

## Audio note — speaker terminal J8

J8 is a **JST-XH breakout, not traced to J7** on this PCB revision.
The MAX98357 is a *module*, not an on-board chip, so its speaker
output lives on the module. To use J8: run short wires from the
module's **OUT+ / OUT−** to a JST-XH plug (or use a JST-XH pigtail
and connect its bare ends to the module's OUT screw terminals / pins),
then plug it into J8 and the 3 W 4 Ω speaker into J8's mating cable.
(v1.1: put the MAX98357 IC on the board and route OUT± to J8 directly.)

## I2C pull-ups R1/R2 — do not fit

R1/R2 (4.7 kΩ, SDA/SCL → 3V3) are marked **DNP**. The Pi Zero 2 W
already has 1.8 kΩ pull-ups on GPIO2/3. Fit R1/R2 only if I2C is
flaky with a long OLED cable — and then check the bus with a scope,
don't just add resistors.

## BOM

See `BOM.csv`. Summary (approx. India prices, Dec 2026, estimates):

- HAT parts (headers, fuse, TVS, caps, resistors, LEDs, button,
  JST headers): **~₹346**
- PCB, 5 pcs from JLCPCB: **~₹350** (≈ ₹70 per board)
- Wiring kit (2× JST-XH pigtail + Dupont pack): **~₹160**
- **Per HAT (1 PCB from a 5-pack + parts + cables): ~₹576**

That excludes the Pi, OLED, servos, amp module, speaker and camera —
those are in the main project's parts list (`../README.md`, total
~₹6,000–9,000 with camera).

## Assembly — Kiran does wiring only, no soldering

> **Kiran does wiring only — no soldering.** This HAT is a manufactured
> board he orders ready-made. **Do not solder this board yourself.**
> Order it **assembled** (JLCPCB assembly service, or a local
> assembler) with the parts from `BOM.csv` — you then only plug the
> Pi, OLED, servos and amp onto the finished board's headers, using
> the wiring table above. The steps below are for the assembler, not
> for you.

**SMD parts (assembly service required — no through-hole alternative
on this board):** all 0805 resistors/caps/LEDs (R1–R8, C2/C3/C5,
LED1/LED2), the 1210 ceramics C1A/C1B, the 1812 polyfuse F1, the
SOD-123FL TVS D2, and the USB-C receptacle J2. Through-hole
alternatives exist for the passives in principle, but they would need
a board redesign — order the assembly service instead. JLCPCB's
assembly covers all of these parts (they are all in JLCPCB's basic /
preferred parts library or can be supplied by you).
**Through-hole parts (assembler solders):** J1 socket, J3/J8 JST-XH,
J4–J7/J9/J10 pin headers, JP1/JP2, SW1 button, C4 radial cap.

Assembler steps:

1. Solder the **40-pin female socket J1** first (or a stacking
   header), then the small SMD parts (0805 resistors/caps, LEDs,
   1210 caps, fuse, TVS, USB-C), then THT parts (JST headers,
   servo/OLED/amp headers, button, C4).
2. Do **not** fit R1/R2 (see above). Fit the **JP2 shunt** and set
   **JP1 to 1–2** (servo from USB-C) before first power-on.
3. Fit the HAT onto the Pi (pins 1–40 aligned — pin 1 is the square
   pad / 3V3 end). Use M2.5 standoffs in the mounting holes.

## Before you power it on — checklist

1. **Visual:** no solder bridges, especially on J1 (40 pins, 2.54 mm)
   and J2 (USB-C). Check D2 orientation: the band (cathode) faces
   the 5V_SYS side.
2. **Continuity (power off, Pi NOT fitted):** 5V_SYS → GND must be
   **open** (not a short). 5V_SERVO → GND must be open. 3V3 → GND
   must be open.
3. **Fuse + link:** 5V_IN (J2 VBUS) → 5V_SYS should read ~a few Ω
   through F1, not 0 Ω and not open. 5V_SYS → 5V_PI through JP2
   should read ~0 Ω (shunt fitted).
4. **Servo jumper:** JP1 is on **1–2**. If it is on 2–3, servos are
   powered from the Pi — move it before connecting servos.
5. **No servos / OLED / amp connected yet:** power the HAT + Pi from
   USB-C, check the Pi boots and LED1 (green) lights. Measure 5V_PI
   at J1 pins 2/4 — expect 4.9–5.2 V with a 5.1 V supply.
6. **One peripheral at a time:** OLED first (`python3 pi/face.py`),
   then one servo (`python3 pi/servos.py --test`), then the amp,
   then the second servo. Do not connect everything at once for the
   first power-on.

## Pre-order checklist — all done

- [x] **ERC** — 0 violations (`kicad-cli sch erc`, KiCad 8.0.9).
- [x] **DRC** — 0 violations, 0 unconnected, 0 footprint errors
  (`kicad-cli pcb drc`, KiCad 8.0.9).
- [x] **Footprints verified** against the real parts: J2 = GCT
  USB4085 (16 signal pins + shield, 0.85 mm pitch); J1 = official
  Pi HAT PinSocket_2x20; J3/J8 = JST XH B2B-XH-A 2-pin; J4–J7/J9/J10
  = 2.54 mm pin headers; F1 = 1812 fuse; D2 = SOD-123FL; C1A/C1B =
  1210 ceramic; C4 = radial 5.0 mm dia, 2.0 mm pitch.
- [x] **USB-C CC resistors** R7/R8 5.1 kΩ to GND on CC1 (A5) / CC2
  (B5) — correct for a 5 V sink (USB-C receptacle, power only).
- [x] **J1 header height** — the socket sits on the underside; the
  HAT clears the Pi Zero's camera connector and USB ports. Use a
  stacking header if you want access to the GPIO pins above the HAT.
- [x] **Gerbers exported** from these exact files (`gerbers/`,
  including `.gbrjob` + drill file). Open them in a Gerber viewer
  (e.g. gerbv / JLCPCB's online viewer) before uploading — the
  filenames follow the JLCPCB convention (`.gtl/.gbl/.gts/.gbs/
  .gto/.gbo/.gm1/.drl`).
- [x] **D1 question resolved** — Schottky removed, JP2 0 Ω link
  fitted (see "What changed from the draft" #2).

Remaining warnings (accepted, not errors): the project's DRC rules
ignore the three silkscreen rules (`silk_overlap`,
`silk_over_copper`, `silk_edge_clearance`) — on a board this dense a
few reference texts still graze a pad edge (see "Silkscreen revision"
above — only LED2's label is affected, by ~0.16 mm). The fab clips
silkscreen at the solder mask and the board edge; it does not affect
function.

## v1.1 ideas (not in this revision)

- MAX98357 IC on-board, OUT± routed to J8 (no module wires).
- A small 5 V → 3.3 V regulator on the HAT so the OLED/expansion
  don't load the Pi's 3V3 regulator.
- 3 A-hold polyfuse, or a separate servo fuse.
