// =====================================================================
// Chitty — compact desktop companion robot housing
// Parametric OpenSCAD design. Units: mm.  OpenSCAD 2021.01+.
//   Render all (preview):  openscad chitty-housing.scad
//   Export one part:       openscad -o stl/base_bottom.stl -D PART=1 chitty-housing.scad
//   PART: 0=all (preview)  1=base_bottom  2=base_top  3=turntable
//         4=head_shell  5=head_front  6=head_back  7=tilt_bracket
//
// ASSEMBLY (see housing/README.md for the full guide):
//   base_bottom  -> Pi Zero 2 W + HAT + speaker + amp inside
//   base_top     -> lid, pan-servo pocket underneath, cable slot
//   turntable    -> pan-servo horn screws to this, head sits on it
//   tilt_bracket -> screws to turntable, holds tilt servo + pivot
//   head_shell   -> pivots on tilt servo horn (right) + pin (left)
//   head_front   -> OLED window + camera hole, screws to head_shell
//   head_back    -> removable panel, screws to head_shell
//
// FIT NOTES (verify against YOUR parts before printing — see README):
//   * Speaker assumed 28 mm dia round, 3 W 4 ohm mini speaker.
//     A 40 mm speaker does not fit the 34 mm tall base — see the
//     SPEAKER_DIA note in the parameters section.
//   * OLED module assumed 27 x 27 mm PCB, holes ~23 mm apart.
//   * Camera Module 3 assumed 25 x 24 mm PCB, lens barrel ~8 mm dia.
//   * Pi Zero CSI cable MUST be the Zero cable (15-pin to 22-pin),
//     ~30 cm long, for the slack loop inside the head.
// =====================================================================

PART = 0;

// ------------------------------------------------------------------
// Parameters — edit these, everything else follows
// ------------------------------------------------------------------
wall        = 3;     // shell wall thickness
clearance   = 0.6;   // general clearance around fitted parts

// --- Base (rounded square, ~10 x 10 cm footprint) ---
base_w      = 100;
base_d      = 100;
base_h      = 34;
base_r      = 15;    // corner radius
base_floor  = 3;     // bottom plate thickness

// --- Pan axis (head centre), offset forward so the servo pocket
//     clears the Pi at the rear ---
pan_x       = 0;
pan_y       = 8;

// --- Pi Zero 2 W (65 x 30 mm, holes 58 x 23 mm apart) ---
pi_w        = 65;
pi_d        = 30;
pi_cx       = 0;
pi_cy       = -26;   // Pi centre (rear of base)
pi_post_h   = 6;     // standoff height above floor
pi_hole_dx  = 58;
pi_hole_dy  = 23;

// --- Pan servo SG90 (body 22.8 x 12.2 x 28.8, shaft on top) ---
//     Lying flat, shaft up: footprint 23 (x) x 29 (y), height 12.2
servo_body_x = 23;
servo_body_y = 29;
servo_body_z = 12.2;
pan_pocket_x = 25;   // pocket size (body + clearance)
pan_pocket_y = 31;
pan_pocket_d = 14;   // pocket depth below base_top

// --- Turntable ---
tt_dia      = 62;
tt_h        = 4;
tt_hub_dia  = 20;

// --- Head (rounded box) ---
head_w      = 64;
head_d      = 44;
head_h      = 56;
head_r      = 8;
tilt_axis_z = 22;    // tilt pivot height above turntable top

// --- OLED face (SSD1306 0.96", module ~27 x 27, glass 23 x 12) ---
oled_mod_w  = 27;
oled_mod_h  = 27;
oled_win_w  = 24;    // window in front panel (>= glass 23, < module 27)
oled_win_h  = 13;
oled_cz     = 30;    // OLED window centre height in head coords
oled_post_dx = 23;   // OLED mounting-hole spacing (VERIFY on your module)
oled_post_len = 3;    // OLED posts are SHORT on purpose: the module
                      // sits ~4 mm behind the window, and the tilt
                      // servo's front face clears the module's back
                      // by ~3.5 mm. Longer posts would push the
                      // module into the servo. Header pins on the
                      // OLED must face UP (away from the servo).

// --- Camera Module 3 (PCB 25 x 24, lens barrel ~8 mm dia) ---
cam_lens_d  = 10;    // hole in front panel (barrel 8 + clearance)
cam_cz      = 46;    // camera centre height in head coords
cam_post_dx = 21;    // camera mounting-hole spacing (VERIFY on your module)

// --- Speaker (round 28 mm dia, 3 W 4 ohm mini speaker) ---
//     A 40 mm speaker does NOT fit: the base is only 34 mm tall,
//     so a 40 mm round needs z -3..37. Use a 28 mm speaker on the
//     front face. If you already own a 40 mm speaker, either mount
//     it facing up through the base_top (grille in the lid) or raise
//     base_h to 46 and re-export.
speaker_dia = 28;
speaker_cx  = -18;   // centre on front face of base
speaker_cz  = 17;

// --- Mic / power cutouts on base ---
mic_hole_d  = 8;
mic_cx      = 32;
mic_cz      = 17;
usbc_w      = 12;    // USB-C power cutout, rear face
usbc_h      = 7;
otg_w       = 12;    // micro-USB OTG slot, rear face (USB mic)
otg_h       = 6;

// --- Cable channel through pan axis (CSI ribbon is 15 mm wide) ---
cable_slot_x = 18;
cable_slot_y = 6;

screw_m25   = 2.5;   // M2.5 clearance hole
screw_m2    = 2.0;   // M2 clearance hole
lid_hole_dx = 44;    // base lid screw positions (+/-)
lid_hole_dy = 44;

// Derived
base_top_z  = base_h;              // top of base
tt_top_z    = base_h + wall + tt_h; // top of turntable = 41
// Head bottom gap: 12 mm neck. This is NOT cosmetic — at +/-30 deg
// tilt the head's bottom corners swing on a 31.1 mm radius around
// the pivot (hypot(22, 22)); the pivot sits 12 + 22 = 34 mm above
// the turntable, so the lowest corner stays 34 - 31.1 = 2.9 mm
// clear. With a 2 mm gap the corners would hit the turntable.
head_bot_z  = tt_top_z + 12;       // head bottom (12 mm neck)
total_h     = head_bot_z + head_h; // 109 mm

// --- Tilt pivot geometry in bracket-local coords ---
// The tilt servo's shaft MUST sit on the head's pivot axis. The
// bracket sits on the turntable (top at tt_top_z + 2), the head
// bottom is at head_bot_z, and the pivot is tilt_axis_z above the
// head bottom — so in bracket-local coords the axis is at:
tilt_axis_br = head_bot_z + tilt_axis_z - tt_top_z - 2;  // = 32

// ------------------------------------------------------------------
// Helpers
// ------------------------------------------------------------------
module rounded_rect(w, d, r) {
    hull() {
        translate([-w/2+r, -d/2+r]) circle(r=r);
        translate([ w/2-r, -d/2+r]) circle(r=r);
        translate([-w/2+r,  d/2-r]) circle(r=r);
        translate([ w/2-r,  d/2-r]) circle(r=r);
    }
}
module rounded_box(w, d, h, r) {
    linear_extrude(height=h) rounded_rect(w, d, r);
}
// Panel in the XZ plane (for head front/back), thickness t along Y
module panel_xz(w, h, t, r) {
    rotate([90, 0, 0])
        linear_extrude(height=t)
            rounded_rect(w, h, r);
}
module hole_y(d, len) {  // cylinder along Y
    rotate([90, 0, 0]) cylinder(d=d, h=len, $fn=48);
}
module hole_x(d, len) {  // cylinder along X
    rotate([0, 90, 0]) cylinder(d=d, h=len, $fn=48);
}
module hex_nut(d_flat, h) {  // hex recess, d_flat = across flats
    cylinder(d=d_flat / cos(30), h=h, $fn=6);
}

// ------------------------------------------------------------------
// PART 1 — base_bottom
// Shell 100x100x34, Pi posts, speaker pocket + grille, mic hole,
// rear USB-C / OTG cutouts, side vents, ballast nut bosses, lid bosses.
// ------------------------------------------------------------------
module base_bottom() {
    difference() {
        union() {
            // shell
            rounded_box(base_w, base_d, base_h, base_r);
            // ballast bosses on the floor (M8 nut traps, ~25 g each)
            for (sx = [-36, 36]) for (sy = [-18, 18])
                translate([sx, sy, base_floor])
                    cylinder(d=16, h=8, $fn=32);
            // Pi standoff posts (tops at z = 9)
            for (sx = [-1, 1]) for (sy = [-1, 1])
                translate([pi_cx + sx*pi_hole_dx/2,
                           pi_cy + sy*pi_hole_dy/2, base_floor])
                    cylinder(d=6, h=pi_post_h, $fn=24);
            // lid screw bosses at corners
            for (sx = [-1, 1]) for (sy = [-1, 1])
                translate([sx*lid_hole_dx, sy*lid_hole_dy, base_floor])
                    cylinder(d=8, h=base_h - base_floor - 1, $fn=24);
            // speaker retaining ring, inside front wall
            translate([speaker_cx, base_d/2 - wall, speaker_cz])
                rotate([90, 0, 0])
                    difference() {
                        cylinder(d=speaker_dia + 6, h=4, $fn=64);
                        cylinder(d=speaker_dia, h=5, $fn=64);
                    }
        }
        // interior cavity (open top)
        translate([0, 0, base_floor])
            rounded_box(base_w - 2*wall, base_d - 2*wall,
                        base_h - base_floor + 1, base_r - wall);
        // ballast hex recesses (M8 nut, across flats 13.5)
        for (sx = [-36, 36]) for (sy = [-18, 18])
            translate([sx, sy, base_floor + 2])
                hex_nut(13.5, 7);
        // Pi post screw holes (M2.5, blind)
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([pi_cx + sx*pi_hole_dx/2,
                       pi_cy + sy*pi_hole_dy/2, base_floor + 1])
                cylinder(d=2.2, h=pi_post_h, $fn=16);
        // lid screw holes (M2.5)
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([sx*lid_hole_dx, sy*lid_hole_dy, base_floor])
                cylinder(d=2.2, h=base_h, $fn=16);
        // speaker grille: holes through front wall (y = +50 face)
        // grille circle radius 11 around the 28 mm speaker centre
        for (dx = [-8, -4, 0, 4, 8])
            for (dz = [-8, -4, 0, 4, 8])
                if (dx*dx + dz*dz <= 10.5*10.5)
                    translate([speaker_cx + dx, base_d/2 + 1, speaker_cz + dz])
                        hole_y(2.5, 8);
        // mic hole, front face
        translate([mic_cx, base_d/2 + 1, mic_cz]) hole_y(mic_hole_d, 8);
        // USB-C power cutout, rear face (HAT USB-C)
        translate([-usbc_w/2, -base_d/2 - 1, 9])
            cube([usbc_w, 6, usbc_h]);
        // micro-USB slot, RIGHT wall (Pi Zero USB edge faces +X;
        // one wide slot covers power + OTG ports)
        translate([base_w/2 - 1, -38, 9])
            cube([6, 24, 7]);
        // side vents: 2 rows x 3 slots, left and right walls
        for (sx = [-1, 1])
            for (vy = [-25, 0, 25])
                for (vz = [14, 22])
                    translate([sx*(base_w/2 - 2), vy, vz])
                        cube([6, 18, 3], center=true);
    }
}

// ------------------------------------------------------------------
// PART 2 — base_top
// Lid plate 100x100x3, pan-servo pocket underneath, cable slot,
// corner screw holes, rear vent slots.
// ------------------------------------------------------------------
module base_top() {
    difference() {
        union() {
            rounded_box(base_w, base_d, wall, base_r);
            // pan-servo pocket walls (open top, hangs below the lid)
            translate([pan_x, pan_y, -pan_pocket_d])
                difference() {
                    rounded_box(pan_pocket_x + 2*wall, pan_pocket_y + 2*wall,
                                pan_pocket_d, 2);
                    translate([wall, wall, -pan_pocket_d + 1])
                        rounded_box(pan_pocket_x, pan_pocket_y,
                                    pan_pocket_d + 1, 2);
                }
        }
        // cable + pan-shaft slot through the lid (CSI ribbon is 15 wide)
        translate([pan_x - cable_slot_x/2, pan_y - cable_slot_y/2, -1])
            cube([cable_slot_x, cable_slot_y, wall + 2]);
        // lid screw holes
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([sx*lid_hole_dx, sy*lid_hole_dy, -1])
                cylinder(d=screw_m25, h=wall + 2, $fn=16);
        // rear vent slots
        for (vx = [-30, -10, 10, 30])
            translate([vx - 10, -42, -1]) cube([20, 3, wall + 2]);
    }
}

// ------------------------------------------------------------------
// PART 3 — turntable
// Disc dia 62 x 4, hub underneath, pan-horn screw holes, cable slot.
// Sits on the pan-servo horn; head + tilt bracket screw to it.
// ------------------------------------------------------------------
module turntable() {
    difference() {
        union() {
            translate([pan_x, pan_y, 0])
                cylinder(d=tt_dia, h=tt_h, $fn=96);
            // hub under the disc, engages the servo horn
            translate([pan_x, pan_y, -3])
                cylinder(d=tt_hub_dia, h=3, $fn=48);
        }
        // centre hole (horn screw)
        translate([pan_x, pan_y, -4]) cylinder(d=3, h=tt_h + 8, $fn=16);
        // 3x M2 horn screw holes on a 14 mm circle
        for (a = [0, 120, 240])
            translate([pan_x + 7*cos(a), pan_y + 7*sin(a), -4])
                cylinder(d=screw_m2, h=tt_h + 8, $fn=12);
        // cable slot (CSI ribbon + tilt servo wires)
        translate([pan_x - cable_slot_x/2, pan_y - cable_slot_y/2, -4])
            cube([cable_slot_x, cable_slot_y, tt_h + 8]);
        // tilt-bracket screw holes (4x M2.5, relative to pan axis)
        for (sx = [-24, 24]) for (sy = [-14, 14])
            translate([sx, pan_y + sy, -4]) cylinder(d=screw_m25, h=tt_h + 8, $fn=16);
    }
}

// ------------------------------------------------------------------
// PART 4 — head_shell
// Rounded box 64 x 44 x 56, open front/back/bottom, top closed.
// Corner posts for front/back panels, pivot bosses at tilt axis.
// Local origin: head bottom centre (sits 2 mm above turntable top).
// ------------------------------------------------------------------
module head_shell() {
    difference() {
        union() {
            // top plate
            translate([0, 0, head_h - wall])
                rounded_box(head_w, head_d, wall, head_r);
            // left / right walls
            for (sx = [-1, 1])
                translate([sx*(head_w/2 - wall/2), 0, (head_h - wall)/2])
                    cube([wall, head_d, head_h - wall], center=true);
            // bottom front + back strips (front-panel seat)
            for (sy = [-1, 1])
                translate([0, sy*(head_d/2 - wall/2), 3])
                    cube([head_w, wall, 6], center=true);
            // corner posts for front/back panel screws
            for (sx = [-1, 1]) for (sy = [-1, 1])
                translate([sx*(head_w/2 - 5), sy*(head_d/2 - 5), 0])
                    cylinder(d=6, h=head_h - wall, $fn=20);
            // pivot bosses on left/right walls (tilt axis)
            for (sx = [-1, 1])
                translate([sx*(head_w/2 - 5), 0, tilt_axis_z])
                    rotate([0, 90, 0])
                        cylinder(d=12, h=4, $fn=32);
        }
        // hollow out the middle (open front/back/bottom)
        translate([0, 0, -1])
            rounded_box(head_w - 2*wall, head_d - 2*wall,
                        head_h - wall + 1, head_r - wall);
        // corner-post screw holes (M2.5)
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([sx*(head_w/2 - 5), sy*(head_d/2 - 5), -1])
                cylinder(d=2.2, h=head_h, $fn=12);
        // right pivot: servo-shaft hole (dia 8) + 2 horn screw holes
        translate([head_w/2 - 2, 0, tilt_axis_z]) hole_x(8, 8);
        for (dy = [-6, 6])
            translate([head_w/2 - 2, dy, tilt_axis_z]) hole_x(screw_m2, 8);
        // left pivot: pin hole (dia 3)
        translate([-head_w/2 - 2, 0, tilt_axis_z]) hole_x(3, 8);
    }
}

// ------------------------------------------------------------------
// PART 5 — head_front
// Front panel 64 x 56 x 3: OLED window 24x13, camera hole dia 10,
// OLED + camera mounting posts behind, corner screw holes.
// Local origin: panel centre, front face at y = +head_d/2.
// ------------------------------------------------------------------
module head_front() {
    difference() {
        union() {
            translate([0, 0, head_h/2])
                panel_xz(head_w, head_h, wall, 6);
            // OLED mounting posts (behind panel, y negative = inside)
            // 3 mm long: module sits just behind the window, clear
            // of the tilt servo (see oled_post_len note above)
            for (sx = [-1, 1])
                translate([sx*oled_post_dx/2, -wall - 1, oled_cz])
                    rotate([90, 0, 0])
                        cylinder(d=5, h=oled_post_len, $fn=20);
            // camera mounting posts
            for (sx = [-1, 1])
                translate([sx*cam_post_dx/2, -wall - 4, cam_cz])
                    rotate([90, 0, 0])
                        cylinder(d=5, h=8, $fn=20);
        }
        // OLED window (cube extends +Y from its origin, so start
        // behind the panel at y = -4 to cut through y = -3..0)
        translate([-oled_win_w/2, -wall - 1, oled_cz - oled_win_h/2])
            cube([oled_win_w, wall + 2, oled_win_h]);
        // camera lens hole
        translate([0, 1, cam_cz]) hole_y(cam_lens_d, wall + 2);
        // corner screw holes (M2.5)
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([sx*(head_w/2 - 5), 1,
                       head_h/2 + sy*(head_h/2 - 5)])
                hole_y(screw_m25, wall + 2);
        // OLED post screw holes (M2) — from the front, through
        // the panel and into the posts behind it
        for (sx = [-1, 1])
            translate([sx*oled_post_dx/2, 1, oled_cz])
                hole_y(screw_m2, wall + oled_post_len + 2);
        // camera post screw holes (M2)
        for (sx = [-1, 1])
            translate([sx*cam_post_dx/2, 1, cam_cz])
                hole_y(screw_m2, 16);
    }
}

// ------------------------------------------------------------------
// PART 6 — head_back
// Removable rear panel 64 x 56 x 3: vent slots, finger notches,
// corner screw holes. Take it off to reach the wiring.
// ------------------------------------------------------------------
module head_back() {
    difference() {
        translate([0, 0, head_h/2])
            panel_xz(head_w, head_h, wall, 6);
        // vent slots (cube extends +Y, so start behind the panel)
        for (vz = [36, 42, 48])
            translate([-10, -wall - 1, vz]) cube([20, wall + 2, 3]);
        // finger notches on the bottom edge (pull the panel off)
        for (sx = [-16, 16])
            translate([sx, 1, -1]) hole_y(12, wall + 2);
        // corner screw holes (M2.5)
        for (sx = [-1, 1]) for (sy = [-1, 1])
            translate([sx*(head_w/2 - 5), 1,
                       head_h/2 + sy*(head_h/2 - 5)])
                hole_y(screw_m25, wall + 2);
    }
}

// ------------------------------------------------------------------
// PART 7 — tilt_bracket
// Base plate 56 x 30 x 3 (screws to turntable), a shelf that holds
// the tilt SG90 with its shaft along X on the head's pivot axis
// (tilt_axis_br in bracket-local coords), and a left pivot cheek
// with a pin hole. The servo sits on the shelf (top at
// tilt_axis_br - 6), so its shaft axis is at tilt_axis_br.
// Hold it to the shelf with two zip ties through the shelf slots.
// Local origin: plate centre, on top of the turntable.
// ------------------------------------------------------------------
module tilt_bracket() {
    difference() {
        union() {
            // base plate
            cube([56, 30, wall], center=true);
            // shelf supports (top at tilt_axis_br - 6, i.e. the
            // shelf underside; the servo sits on the shelf)
            for (bx = [2, 32])
                translate([bx, 0, wall + (tilt_axis_br - 9)/2])
                    cube([3, 26, tilt_axis_br - 9], center=true);
            // shelf (top at tilt_axis_br - 6; servo axis is 6 mm
            // above the shelf, at tilt_axis_br)
            translate([17, 0, tilt_axis_br - 7.5])
                cube([34, 26, 3], center=true);
            // left pivot cheek (hole at tilt_axis_br, 4 mm above it)
            translate([-25.5, -11.5, wall])
                cube([3, 23, tilt_axis_br + 1], center=false);
        }
        // base-plate screw holes (4x M2.5, match turntable)
        for (sx = [-24, 24]) for (sy = [-14, 14])
            translate([sx, sy, -2]) cylinder(d=screw_m25, h=wall + 4, $fn=16);
        // zip-tie slots in the shelf
        for (bx = [8, 26])
            translate([bx, 0, tilt_axis_br - 7.5]) cube([2, 28, 4], center=true);
        // left pivot pin hole (dia 3, axis along X, at tilt_axis_br)
        translate([-26, 0, tilt_axis_br]) hole_x(3, 8);
    }
}

// ------------------------------------------------------------------
// Assembled preview (PART = 0)
// ------------------------------------------------------------------
module assembled() {
    base_bottom();
    translate([0, 0, base_top_z]) base_top();
    translate([0, 0, base_top_z + wall]) turntable();
    // tilt bracket sits on the turntable (plate centre at pan axis)
    translate([0, pan_y, tt_top_z + 2]) tilt_bracket();
    translate([0, pan_y, head_bot_z]) {
        head_shell();
        translate([0, head_d/2, 0]) head_front();
        translate([0, -head_d/2 + wall, 0]) head_back();
    }
    // ghost: Pi Zero (for fit reference only, not printed)
    %translate([pi_cx, pi_cy, base_floor + pi_post_h])
        cube([pi_w, pi_d, 1.6], center=true);
    // ghost: pan servo in its pocket
    %translate([pan_x, pan_y, base_top_z - pan_pocket_d + 2])
        cube([servo_body_x, servo_body_y, servo_body_z], center=true);
}

if (PART == 0) assembled();
if (PART == 1) base_bottom();
if (PART == 2) base_top();
if (PART == 3) turntable();
if (PART == 4) head_shell();
if (PART == 5) head_front();
if (PART == 6) head_back();
if (PART == 7) tilt_bracket();

echo(str("TOTAL HEIGHT: ", total_h, " mm (target ~100, neck adds 10)"));
echo(str("HEAD SWING RADIUS: ",
         sqrt(pow(head_w/2, 2) + pow(head_d/2, 2)), " mm (base half-width 50)"));
