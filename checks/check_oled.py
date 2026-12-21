"""Check the OLED face (SSD1306, 128x64, I2C address 0x3C).

Real hardware: I2C bus 1 must exist, the display must answer at 0x3C,
and frames must render + reach the display (blink eyes, all expressions).
Mock mode: the I2C scan and the display are simulated, but the real
rendering code (``pi.face.render_frame``) is exercised for every
expression, and blink-on vs blink-off frames must differ.

Usage:
    python3 checks/check_oled.py [--mock]
Exit: 0 = PASS, 1 = FAIL.

Fixes for common failures are printed by the failing sub-check; see
also checks/README.md.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import Check, output_dir, parse_args, run_cmd  # noqa: E402

try:
    from pi import config  # noqa: E402
    from pi.face import EXPRESSIONS, OledFace, render_frame  # noqa: E402
except ImportError as e:  # pragma: no cover - only if pi/ is broken
    print(f"FAIL: check_oled — cannot import pi.face: {e}")
    raise SystemExit(1)


def _scan_i2c() -> list[int]:
    """Addresses seen on I2C bus 1 (via i2cdetect). Empty list on error."""
    rc, out, _ = run_cmd(["i2cdetect", "-y", "1"], timeout=10)
    if rc != 0:
        return []
    found = []
    for token in out.split():
        try:
            v = int(token, 16)
        except ValueError:
            continue
        if 0x03 <= v <= 0x77:
            found.append(v)
    return found


def main() -> int:
    args = parse_args("Check the SSD1306 OLED face")
    chk = Check("oled", args.mock)

    # 1. I2C bus present.
    if args.mock:
        chk.sub("I2C bus /dev/i2c-1 present", True, "mock: simulated present")
        addrs = [config.OLED_I2C_ADDRESS]
    else:
        chk.sub("I2C bus /dev/i2c-1 present",
                os.path.exists("/dev/i2c-1"),
                "fix: sudo raspi-config nonint do_i2c 0, then reboot"
                if not os.path.exists("/dev/i2c-1") else "")
        addrs = _scan_i2c()
        chk.sub("i2cdetect runs", bool(addrs) or os.path.exists("/dev/i2c-1"),
                "fix: sudo apt install i2c-tools")

    # 2. Display answers at the configured address (0x3C).
    chk.sub(f"OLED answers at 0x{config.OLED_I2C_ADDRESS:02X}",
            config.OLED_I2C_ADDRESS in addrs,
            f"scan found: {[hex(a) for a in addrs]} — fix: check SDA=GPIO2, "
            "SCL=GPIO3, VCC=3V3 (not 5V), GND; some modules use 0x3D, "
            "set OLED_I2C_ADDRESS in pi/config.py" if
            config.OLED_I2C_ADDRESS not in addrs else "")

    # 3. Every expression renders, and blink changes the frame.
    ok = True
    for expr in EXPRESSIONS:
        try:
            frame = render_frame(expr)
            ok = ok and frame.size == (config.OLED_WIDTH, config.OLED_HEIGHT)
        except Exception as e:  # noqa: BLE001 - report, don't crash
            ok = False
            print(f"  render failed for {expr!r}: {e}")
    chk.sub(f"all {len(EXPRESSIONS)} expressions render at "
            f"{config.OLED_WIDTH}x{config.OLED_HEIGHT}", ok)
    open_eyes = render_frame("idle", blink=False)
    shut_eyes = render_frame("idle", blink=True)
    chk.sub("blink changes the frame (eyes open vs closed)",
            list(open_eyes.getdata()) != list(shut_eyes.getdata()))

    # 4. Drive the display (real) / render to a file (mock).
    face = OledFace(hardware=not args.mock)
    if args.mock:
        path = os.path.join(output_dir(), "oled_test.png")
        face.set_expression("happy")
        face.save(path)
        chk.sub("face renders to a file in mock mode",
                os.path.isfile(path) and os.path.getsize(path) > 0, path)
    else:
        if not face.hardware:
            chk.sub("OLED driver opened the display", False,
                    "fix: check wiring/address above; luma.oled must be "
                    "installed (bash tools/install.sh)")
        else:
            for expr in ("idle", "happy", "listening"):
                face.set_expression(expr)
                face.tick()
            chk.sub("frames pushed to the real display", True,
                    "look at the OLED: you should have seen idle, happy, "
                    "then listening eyes")

    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
