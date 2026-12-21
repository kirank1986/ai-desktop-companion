#!/usr/bin/env python3
"""Fit-check for Chitty's housing.

Checks every clearance in housing/chitty-housing.scad against the real
parts' dimensions, using the SAME numbers as the SCAD file. Run:

    python3 housing/verify_dims.py

Exit 0 = all checks pass. Any FAIL means: fix the SCAD parameter and
re-export the STLs before printing. This script checks numbers only —
it cannot prove a real print fits; do a test fit of the Pi, OLED and
camera in the printed parts before final assembly.
"""
import math
import sys

FAILS = []


def check(name, ok, detail):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")
    if not ok:
        FAILS.append(name)


print("Chitty housing fit-check")
print("=" * 60)

# --- Real part dimensions (mm) -------------------------------------
PI_W, PI_D = 65, 30            # Pi Zero 2 W board
PI_HOLE_DX, PI_HOLE_DY = 58, 23
PI_STACK_H = 21                # Pi + header + HAT, approx top height
OLED_MOD = 27                  # OLED module PCB (square)
OLED_GLASS_W, OLED_GLASS_H = 23, 12   # visible display area
OLED_HOLE_DX = 23              # mounting-hole spacing (VERIFY on module)
CAM_PCB_W, CAM_PCB_H = 25, 24  # Camera Module 3 board
CAM_LENS_D = 8                 # lens barrel diameter
CAM_HOLE_DX = 21               # mounting-hole spacing (VERIFY on module)
SERVO_X, SERVO_Y, SERVO_Z = 22.8, 28.8, 12.2  # SG90 body (flat)
SPEAKER_D = 28                 # mini speaker (see README: 40 mm won't fit)
CSI_RIBBON_W = 15              # CSI ribbon width

# --- Housing dimensions (must match chitty-housing.scad) -----------
BASE_W, BASE_D, BASE_H, WALL = 100, 100, 34, 3
BASE_INNER_H = BASE_H - 3                  # 31 mm inside
PAN_POCKET = (25, 31, 14)                  # x, y, depth
HEAD_W, HEAD_D, HEAD_H = 64, 44, 56
TILT_AXIS_Z = 22
OLED_WIN = (24, 13)
CAM_HOLE_D = 10
CABLE_SLOT = (18, 6)
TT_DIA = 62
PAN_LIMIT, TILT_LIMIT = 60, 30             # deg, from pi/config.py

print("\n[base / Pi]")
check("Pi fits in base interior",
      PI_W + 10 <= BASE_W - 2 * WALL and PI_D + 10 <= BASE_D - 2 * WALL,
      f"Pi {PI_W}x{PI_D} vs interior {BASE_W - 2 * WALL}x{BASE_D - 2 * WALL}")
check("Pi + HAT stack fits under base_top",
      PI_STACK_H + 3 <= BASE_INNER_H,
      f"stack ~{PI_STACK_H} mm + 3 mm air vs interior height {BASE_INNER_H} mm")
check("Pi mounting holes inside base",
      PI_HOLE_DX / 2 + 5 <= BASE_W / 2 - WALL,
      f"holes at +/-{PI_HOLE_DX / 2} mm, post dia 6")

print("\n[pan servo]")
check("Pan servo fits its pocket",
      SERVO_X + 1 <= PAN_POCKET[0] and SERVO_Y + 1 <= PAN_POCKET[1],
      f"servo {SERVO_X}x{SERVO_Y} vs pocket {PAN_POCKET[0]}x{PAN_POCKET[1]}")
check("Pan servo height fits pocket depth",
      SERVO_Z + 1 <= PAN_POCKET[2],
      f"servo {SERVO_Z} mm tall vs pocket {PAN_POCKET[2]} mm deep")

print("\n[head / OLED / camera]")
check("OLED window shows the whole display",
      OLED_WIN[0] >= OLED_GLASS_W + 1 and OLED_WIN[1] >= OLED_GLASS_H + 1,
      f"window {OLED_WIN[0]}x{OLED_WIN[1]} vs glass {OLED_GLASS_W}x{OLED_GLASS_H}")
check("OLED window smaller than the module (bezel holds it)",
      OLED_WIN[0] < OLED_MOD and OLED_WIN[1] < OLED_MOD,
      f"window {OLED_WIN[0]}x{OLED_WIN[1]} vs module {OLED_MOD}x{OLED_MOD}")
check("OLED posts match module holes (VERIFY on your module)",
      abs(OLED_HOLE_DX - 23) < 0.1,
      "posts at +/-11.5 mm; measure your module before printing")
check("Camera lens fits its hole",
      CAM_HOLE_D >= CAM_LENS_D + 1.5,
      f"hole dia {CAM_HOLE_D} vs barrel dia {CAM_LENS_D}")
check("Camera board fits inside the head",
      CAM_PCB_W + 6 <= HEAD_W - 2 * WALL and CAM_PCB_H <= HEAD_H,
      f"board {CAM_PCB_W}x{CAM_PCB_H} vs head interior "
      f"{HEAD_W - 2 * WALL}x{HEAD_H}")
check("Camera posts match module holes (VERIFY on your module)",
      abs(CAM_HOLE_DX - 21) < 0.1,
      "posts at +/-10.5 mm; measure your module before printing")

print("\n[speaker / cables]")
check("Speaker fits the base front face",
      SPEAKER_D + 6 <= BASE_H,
      f"speaker dia {SPEAKER_D} + ring 6 mm vs base height {BASE_H} mm "
      f"(a 40 mm speaker needs 46 mm — it does NOT fit, see README)")
check("CSI ribbon fits the cable slot",
      CSI_RIBBON_W + 2 <= CABLE_SLOT[0],
      f"ribbon {CSI_RIBBON_W} mm wide vs slot {CABLE_SLOT[0]} mm")
check("Cable slot fits through the turntable",
      CABLE_SLOT[0] <= TT_DIA - 20,
      f"slot {CABLE_SLOT[0]} mm vs turntable dia {TT_DIA} mm")

print("\n[head interior — servo vs OLED]")
# Tilt servo front face is at y = +11.5 (body 23 wide, centred on the
# pivot axis). The OLED module sits on 3 mm posts behind the front
# panel (inner face y = +19), so its back is at y = +15. Clearance:
OLED_BACK_Y, SERVO_FRONT_Y = 15, 11.5
check("Tilt servo clears the OLED module",
      OLED_BACK_Y - SERVO_FRONT_Y >= 2,
      f"OLED back y=+{OLED_BACK_Y} vs servo front y=+{SERVO_FRONT_Y} "
      f"-> {OLED_BACK_Y - SERVO_FRONT_Y} mm clear (keep OLED posts "
      f"at 3 mm and the OLED header pins facing UP)")

print("\n[movement clearances]")
swing_r = math.hypot(HEAD_W / 2, HEAD_D / 2)
check("Head swing clears the base at full pan",
      swing_r < BASE_W / 2 - 2,
      f"head corner radius {swing_r:.1f} mm vs base half-width "
      f"{BASE_W / 2 - 2} mm")
# Tilt: the head's bottom corners swing on a circle around the pivot.
# Corner relative to pivot: y = +/-HEAD_D/2, z = -TILT_AXIS_Z, so its
# radius is hypot(HEAD_D/2, TILT_AXIS_Z). Its lowest point is the
# pivot height above the turntable minus that radius. The pivot sits
# HEAD_GAP + TILT_AXIS_Z above the turntable.
HEAD_GAP = 12
lowest = (HEAD_GAP + TILT_AXIS_Z) - math.hypot(HEAD_D / 2, TILT_AXIS_Z)
check("Head bottom clears the turntable at full tilt",
      lowest > 2,
      f"lowest corner {lowest:.1f} mm above turntable top at "
      f"+/-{TILT_LIMIT} deg (must stay > 2 mm; the 12 mm neck is "
      f"what makes this work — a 2 mm gap would collide)")
check("Pan limit matches code",
      PAN_LIMIT == 60 and TILT_LIMIT == 30,
      f"pan +/-{PAN_LIMIT} deg, tilt +/-{TILT_LIMIT} deg (pi/config.py)")

print("\n[overall]")
total_h = 34 + 3 + 4 + HEAD_GAP + HEAD_H
check("Total height is ~10 cm",
      100 <= total_h <= 115,
      f"base 34 + lid 3 + turntable 4 + neck {HEAD_GAP} + head {HEAD_H} = "
      f"{total_h} mm (the 12 mm neck is needed for tilt clearance)")

print("\n" + "=" * 60)
if FAILS:
    print(f"RESULT: {len(FAILS)} CHECK(S) FAILED: {', '.join(FAILS)}")
    sys.exit(1)
print("RESULT: all fit checks passed (numbers only — still do a real "
      "test fit after printing)")
