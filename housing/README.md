> **ESP32-S3 note (2026-12-28):** this housing was designed for the Raspberry Pi
> version of Chitty (Pi Zero 2 W + HAT in the base, camera hole in the head).
> Chitty is now ESP32-S3 based. The 100 x 100 x 109 mm shape is reused, but the
> base interior needs a new ESP32 mount plate before printing — it has not
> been designed yet — and the camera hole is unused in v1 (no camera).
> Do not print the base as-is expecting the ESP32 board to fit the Pi posts.

# Chitty — Housing / Enclosure

A compact, 3D-printable housing for the desktop companion robot. Two
parts to the design: a **base** that holds the Pi, amp and speaker, and
a **pan-tilt head** that holds the OLED face and the camera. No
soldering anywhere — everything is screws, plug-in headers and zip
ties, and the back panel comes off so you can reach the wiring.

![Assembled preview](previews/assembled.png)
![Front view — OLED window, camera hole, speaker grille](previews/front.png)

## Dimensions

| Item | Size |
|---|---|
| Overall footprint | 100 × 100 mm |
| Overall height | **109 mm** (base 34 + lid 3 + turntable 4 + neck 12 + head 56) |
| Base | 100 × 100 × 34 mm, rounded corners r15, wall 3 mm |
| Head | 64 × 44 × 56 mm, wall 3 mm |
| Turntable | Ø 62 × 4 mm |
| Weight (printed, PLA) | ~180–220 g; ~300–350 g assembled with ballast + parts |

The 109 mm height is 9 mm over the original ~10 cm target. The extra
9 mm is the **12 mm neck** between the turntable and the head, and it
is not cosmetic: at ±30° tilt the head's bottom corners swing on a
31.1 mm radius around the pivot, and with a 2 mm gap they would hit
the turntable. With the 12 mm neck the lowest corner stays 2.9 mm
clear (checked by `verify_dims.py`).

## Files

| File | What it is |
|---|---|
| `chitty-housing.scad` | **The design.** Parametric OpenSCAD source (OpenSCAD 2021.01+). Edit the parameters at the top — every dimension follows from them. |
| `stl/*.stl` | Print-ready STLs, one per part, exported from the SCAD file with OpenSCAD 2021.01 (`openscad -o stl/<part>.stl -D PART=<n> chitty-housing.scad`). |
| `verify_dims.py` | Fit-check script. Run `python3 verify_dims.py` — it checks every clearance against the real parts' dimensions. **19 checks, all passing.** |
| `previews/*.png` | Renders of the assembled robot (OpenSCAD, via Xvfb). **Not in the GitHub repo** — the push tool only accepts text files. Regenerate with OpenSCAD from `chitty-housing.scad` (see "Files" note below). |

### Printable parts (7)

| # | Part (STL) | What it holds | Print orientation |
|---|---|---|---|
| 1 | `base_bottom.stl` | Pi Zero + HAT, speaker, amp, ballast bosses, Pi posts, lid bosses | Flat on its bottom (as modelled) |
| 2 | `base_top.stl` | Lid + pan-servo pocket hanging underneath, cable slot, rear vents | Flat, pocket facing **down** (supports needed under the pocket rim — see below) |
| 3 | `turntable.stl` | Pan disc, screws to the pan-servo horn | Flat, hub facing down |
| 4 | `head_shell.stl` | Head walls + top, corner posts, pivot bosses | Upside down (top face on the bed) — no supports |
| 5 | `head_front.stl` | OLED window 24×13, camera hole Ø10, OLED + camera posts | Flat on its back (posts facing up) |
| 6 | `head_back.stl` | Removable rear panel, vents, finger notches | Flat |
| 7 | `tilt_bracket.stl` | Tilt-servo shelf + left pivot cheek, screws to turntable | Flat on its base plate |

## Print settings

- **Material:** PLA (PETG if the robot will sit in a hot room / sunlight — PLA softens above ~50 °C)
- **Layer height:** 0.2 mm
- **Walls:** 3 perimeters (1.2 mm) — the 3 mm shell walls need this for the screw holes to hold
- **Infill:** 20% gyroid for most parts; **40% for `base_bottom`** (weight + stability — the head moves, the base must not)
- **Supports:** only `base_top` (under the pan-servo pocket rim) and `head_shell` if your slicer insists on the pivot bosses. Everything else is designed support-free: no overhang steeper than 45°, no bridge longer than 20 mm.
- **Brim:** a 5 mm brim on `head_front` / `head_back` (thin panels warp); none needed elsewhere
- **Nozzle / bed:** 0.4 mm nozzle, 200–210 °C PLA, 60 °C bed
- **Print time (estimate):** ~7–9 hours total for all 7 parts on a typical bed-slinger at 0.2 mm

## What goes where

```
              ┌──────────────────┐
              │  OLED 24×13 win  │  head_front: OLED behind window,
              │  camera hole Ø10 │  Camera Module 3 behind the hole
              │  (head 64×44×56)│  tilt servo inside, on its shelf
              └──────┬───────────┘
              12 mm neck (cable channel: CSI ribbon + servo wires)
          ┌──────────┴──────────┐
          │  turntable Ø62      │  screws to pan-servo horn (3× M2)
          ├─────────────────────┤
          │  base_top (lid)     │  pan servo in pocket underneath
          │  base 100×100×34   │  Pi Zero + HAT, amp, 28 mm speaker
          │  speaker grille     │  mic hole, USB-C rear, vents
          └─────────────────────┘
```

### Base (inside, top view)

- **Pi Zero 2 W** — rear, on 4 × Ø6 posts (holes 58 × 23 mm apart, M2.5 screws). **Mount it with the GPIO edge facing FRONT (+Y)** so the CSI ribbon routes forward to the centre cable slot. The micro-USB ports face the right wall, where the wide slot is.
- **HAT** — on the Pi's 40-pin header, USB-C power jack facing the rear cutout (12 × 7 mm). Measure the cutout against your HAT before printing — HAT USB-C positions vary.
- **Speaker** — 28 mm round, in the retaining ring behind the front grille, held with a dab of hot glue or foam tape. Wires to the amp OUT+/OUT−.
- **MAX98357 amp module** — double-sided foam tape to the base floor, front-left.
- **Ballast** — 4 × M8 nuts in the hex bosses in the floor (~25 g each, ~100 g total). Without ballast the head's movement can rock the base; with it, it stays put. Coins or washers work too.
- **USB mic** — external, plugged into the Pi's micro-USB OTG port (right-wall slot). Its cable comes through the same slot. A tiny USB mic dongle can also sit inside the base with its tip at the front mic hole (Ø8).

### Head (inside)

- **OLED** — behind the front panel on 3 mm posts (M2 screws, holes 23 mm apart). **The posts are short on purpose:** the module sits ~4 mm behind the window, and the tilt servo's front face clears the module's back by 3.5 mm. Longer posts would push the module into the servo. **Mount the OLED with its 4-pin header facing UP** (away from the servo).
- **Camera Module 3** — behind the front panel on 8 mm posts (M2 screws, holes 21 mm apart), lens through the Ø10 hole. The lens barrel is ~8 mm, so it sits 1 mm clear all round.
- **Tilt servo (SG90)** — on the tilt-bracket shelf, shaft along +X, held by two zip ties through the shelf slots. Its horn screws to the head's right wall (2 × M2). The left side pivots on a Ø3 pin through the bracket cheek.
- **Cables** — OLED I2C (4 wires) + tilt-servo wires + the CSI ribbon all pass through the 18 × 6 mm centre slot in the turntable and base lid. **Leave a slack loop of CSI ribbon inside the head** — the ribbon must survive ±60° of pan without pulling. Use a **30 cm Pi Zero CSI cable**, not the short one that ships with the camera. Cable-tie the servo wires to the bracket so the tilt servo doesn't tug them.

## Assembly order (wiring only, no soldering)

1. **Test-fit first, before any wiring.** Print `base_bottom`, `head_front`, `turntable`. Check: Pi drops onto its posts, OLED sits behind its window, camera lens pokes through its hole, SG90 drops into the pan pocket. If anything is tight, check the "Fit risks" section below — do not force parts.
2. **Base:** fit 4 × M8 nuts into the ballast bosses. Screw the Pi to its posts (4 × M2.5 × 6). Fit the HAT onto the Pi header. Stick the amp module to the floor with foam tape. Fit the speaker into its ring (hot glue / foam tape). Screw `base_top` down with 4 × M2.5 × 10 (into the corner bosses).
3. **Pan servo:** drop the SG90 into the pocket under `base_top` (shaft up), horn on top. Screw the `turntable` to the horn (1 × M3 centre screw + 3 × M2). Check the turntable spins freely by hand — if it rubs the lid, loosen the horn screw half a turn.
4. **Tilt bracket:** screw it to the turntable (4 × M2.5 × 8). Zip-tie the tilt SG90 to its shelf, shaft pointing +X (right). Fit the Ø3 pivot pin through the left cheek.
5. **Head:** screw the OLED (header UP) and camera to `head_front` (M2 screws). Plug the CSI ribbon into the camera, route it down through the head bottom, the turntable slot and the lid slot, into the Pi — leave a slack loop inside the head. Wire the OLED (4 Dupont wires) the same way.
6. **Hang the head:** slide `head_shell` down over the tilt bracket, line the right pivot hole up with the servo shaft, screw the servo horn to the right wall (2 × M2 through the wall into the horn). Fit the left pivot pin through the left wall into the cheek. Screw `head_front` on (4 × M2.5), then `head_back` (4 × M2.5).
7. **Centre it:** power up, run `python3 pi/servos.py --test` (or the `checks/check_servos.py` script) and confirm pan ±60° / tilt ±30° move freely with no rubbing. If the head buzzes at the ends, the horn is a tooth off — re-seat it at centre.
8. **Run the checks:** `python3 checks/check_all.py` on the Pi — OLED, servos, camera, mic, speaker, speech, brain, power, smooth.

## Fasteners & small parts (for the housing alone)

| Item | Qty | Notes |
|---|---|---|
| M2.5 × 6 mm screw | 4 | Pi to its posts |
| M2.5 × 10 mm screw | 4 | Base lid to corner bosses |
| M2.5 × 8 mm screw | 8 | Tilt bracket to turntable (4) + head panels (4 + 4 = 8 — buy 12) |
| M2 × 6 mm screw | 8 | OLED (2) + camera (2) + servo horn to head wall (2) + turntable to pan horn (3, buy 10) |
| M3 × 8 mm screw | 1 | Pan-servo horn centre screw (usually included with the servo) |
| Ø3 × 12 mm pin (or a cut M3 screw) | 1 | Left tilt pivot |
| M8 nut (steel, ~25 g each) | 4 | Ballast in the floor bosses |
| Zip ties, small (10 cm) | 2 | Tilt servo to its shelf |
| Double-sided foam tape | 1 strip | Amp module + speaker |
| Rubber feet, Ø12 self-adhesive | 4 | Under the base |

Screw lengths assume the printed holes as modelled (Ø2.2 pilot for M2.5, Ø2.0 for M2 — the screws tap their own thread in PLA). If a hole is loose, a drop of threadlock / superglue on the screw holds it.

## Fit risks — read before printing

These are the things the numbers alone cannot prove. All of them are
flagged in `verify_dims.py` where they can be checked, and here where
they cannot.

1. **OLED mounting holes — VERIFY.** The posts are at 23 mm apart, which matches the common 0.96" module, but modules vary. Measure the hole spacing on *your* OLED before printing `head_front`. If it differs, change `oled_post_dx` in the SCAD and re-export.
2. **Camera mounting holes — VERIFY.** Same story: posts at 21 mm apart. Measure your Camera Module 3.
3. **HAT USB-C position — VERIFY.** The rear cutout is 12 × 7 mm at the centre. If your HAT's USB-C sits elsewhere, move `usbc_w`/`usbc_h` (or the cutout's X position) in the SCAD.
4. **Speaker size — CORRECTED.** The shopping list says "3 W, 4 Ω, mini" with no diameter. **A 40 mm speaker does not fit this base** — the base is 34 mm tall and a 40 mm round needs 46 mm. The housing is designed for a **28 mm** round speaker (28 mm 3 W 4 Ω minis are sold by the same shops). If you already bought a 40 mm speaker, either mount it facing up through `base_top` (cut a grille in the lid) or raise `base_h` to 46 and re-export — the total height becomes ~121 mm.
5. **CSI ribbon — bend radius.** The ribbon makes a ~90° turn from the Pi (horizontal) up through the centre slot, then another turn into the camera. Use the 30 cm Zero cable and leave a slack loop inside the head; a short or tightly-bent ribbon will crack at the fold after a few hundred pan cycles. If the image goes pink/green, the ribbon is the first thing to check.
6. **Pan-servo pocket — tight by design.** The pocket is 25 × 31 mm for a 22.8 × 28.8 mm servo: 1.1 mm clearance per side. If your SG90 is a clone with a fatter case, widen `pan_pocket_x`/`pan_pocket_y` by 2 mm.
7. **Tilt-servo horn alignment.** The horn must be centred when the head faces forward, or the head will sit crooked and hit its tilt limits early. Centre the servo (run the servo test) *before* screwing the horn to the head wall.
8. **PLA creep.** The M2.5 screws tap into PLA; they will loosen if you take the panels off repeatedly. For a robot you open often, press M2.5 brass heat-set inserts into the corner posts instead (drill the pilot holes to 3.2 mm first).

## Corrections to the shopping list

Found while designing the housing (the SCAD + `verify_dims.py` are the
authority here, not the earlier lists):

- **Speaker: 28 mm, not 40 mm.** See fit risk #4 above.
- **Pi Zero CSI cable: 30 cm.** The shopping list already has the Zero cable — the 30 cm length matters here for the slack loop, so buy the long one.
- **Fasteners:** the housing needs the screws/nuts/pin/zip-ties in the table above, which the shopping list did not itemise. Add ~₹200–300.
- **Ballast:** 4 × M8 nuts (~₹40) — not in the shopping list.

## What still needs a real print / fit check

- **Nothing here has been printed.** The STLs were exported with OpenSCAD 2021.01, their bounding boxes were measured (base 100×99.8×34, head 64×44×56, turntable Ø62, bracket 62×30×37.5), the renders were visually inspected (OLED window, camera hole, grille, vents all present — two real bugs were found and fixed this way: a missing OLED window and a missing vent cut), and `verify_dims.py` passes 19/19. But no part has been printed, so: print `base_bottom` + `head_front` first, test-fit the Pi / OLED / camera / servos, and only then print the rest.
- **Slicer check:** open the STLs in your slicer (PrusaSlicer / Cura / OrcaSlicer) and confirm no "non-manifold" warnings and that the thin walls (3 mm) slice with 3 perimeters. The STLs are binary, single-solid per part.
- **First-print order:** `base_bottom` → `head_front` → `turntable` → the rest. If the first three fit, the rest will.
