"""Check the pan-tilt head: 2x SG90 servos on GPIO 12/13 (hardware PWM).

Real hardware: servos must be powered from the external 5 V rail (NOT
the Pi's 5 V pin — see README / pcb/README.md), then this script sweeps
pan -45..+45 and tilt -20..+20, nods, shakes and re-centres. Clamping
is verified in code first, so a bad limit can never over-drive a servo.
Mock mode: the same sweep runs against ``MockServo`` and the recorded
command log is checked — no GPIO needed.

Usage:
    python3 checks/check_servos.py [--mock]
Exit: 0 = PASS, 1 = FAIL.

Watch the head while it runs on real hardware: movement should be
smooth, with no buzzing at the ends of travel. Buzzing / jitter at an
end-stop usually means the servo is straining against the bracket —
re-centre it mechanically.
"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import Check, parse_args  # noqa: E402

try:
    from pi import config  # noqa: E402
    from pi.servos import Head  # noqa: E402
except ImportError as e:  # pragma: no cover
    print(f"FAIL: check_servos — cannot import pi.servos: {e}")
    raise SystemExit(1)


def _sweep(head: Head, delay: float) -> list[tuple[str, float]]:
    """Centre, sweep pan + tilt, nod, shake, re-centre. Returns the log."""
    log: list[tuple[str, float]] = []
    head.center()
    log.append(("pan", head.pan))
    log.append(("tilt", head.tilt))
    for a in (-45, -15, 15, 45):
        head.set_pan(a)
        log.append(("pan", head.pan))
        time.sleep(delay)
    for a in (-20, 0, 20):
        head.set_tilt(a)
        log.append(("tilt", head.tilt))
        time.sleep(delay)
    head.nod(times=1, delay=delay)
    head.shake(times=1, delay=delay)
    head.center()
    log.append(("pan", head.pan))
    log.append(("tilt", head.tilt))
    return log


def main() -> int:
    args = parse_args("Check the pan-tilt SG90 servos")
    chk = Check("servos", args.mock)

    # 1. Config sanity — pins and limits are what the PCB/README expect.
    chk.sub("pan on GPIO 12 (HW PWM0), tilt on GPIO 13 (HW PWM1)",
            config.PAN_SERVO_PIN == 12 and config.TILT_SERVO_PIN == 13,
            f"got pan={config.PAN_SERVO_PIN} tilt={config.TILT_SERVO_PIN}")
    chk.sub("limits inside SG90 safe travel (pan +/-60, tilt +/-30)",
            config.PAN_LIMIT_DEG <= 60 and config.TILT_LIMIT_DEG <= 30,
            f"pan={config.PAN_LIMIT_DEG} tilt={config.TILT_LIMIT_DEG}")

    # 2. Clamping: out-of-range angles must never reach the servo.
    head = Head(hardware=not args.mock)
    head.set_pan(500)
    pan_clamped = head.pan == config.PAN_LIMIT_DEG
    head.set_pan(-500)
    pan_clamped = pan_clamped and head.pan == -config.PAN_LIMIT_DEG
    head.set_tilt(500)
    tilt_clamped = head.tilt == config.TILT_LIMIT_DEG
    chk.sub("pan clamps to +/-limit (500 -> limit)", pan_clamped)
    chk.sub("tilt clamps to +/-limit (500 -> limit)", tilt_clamped)

    # 3. Sweep. Real hardware: watch it move. Mock: check the command log.
    delay = 0.0 if args.mock else 0.4
    log = _sweep(head, delay)
    pans = [a for kind, a in log if kind == "pan"]
    tilts = [a for kind, a in log if kind == "tilt"]
    chk.sub("sweep visited -45..+45 pan and -20..+20 tilt",
            min(pans) <= -45 and max(pans) >= 45
            and min(tilts) <= -20 and max(tilts) >= 20,
            f"pan range {min(pans)}..{max(pans)}, tilt {min(tilts)}..{max(tilts)}")
    chk.sub("head returns to centre after sweep",
            head.pan == config.PAN_CENTER_DEG
            and head.tilt == config.TILT_CENTER_DEG,
            f"pan={head.pan} tilt={head.tilt}")
    if not args.mock:
        if getattr(head, "_pan_servo", None) is not None and \
                type(head._pan_servo).__name__ == "MockServo":
            chk.warn("servos fell back to mock on the Pi",
                     "gpiozero not installed or GPIO unavailable — "
                     "run bash tools/install.sh; movement above was NOT real")
        else:
            print("  (watch check: head should have swept smoothly, "
                  "nodded, shaken and re-centred — no buzzing)")
    head.detach()
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
