"""Check power: under-voltage / throttling / temperature on the Pi.

Real hardware: reads ``vcgencmd get_throttled`` (the Pi's own
under-voltage flag — the most common cause of random reboots and servo
glitches) plus core voltage and temperature. The servo-power jumper
(JP1 on the HAT PCB) cannot be read in software, so this script prints
the manual check for it — it is a WARN, not a sub-check.
Mock mode: the ``get_throttled`` bit parsing is exercised against
known values (0x0 clean, 0x1 under-voltage now, 0x50000 occurred).

Throttled bits (see ``vcgencmd get_throttled``):
  bit 0 (0x1)     under-voltage NOW — FAIL, supply is too weak right now
  bit 16 (0x10000) under-voltage has OCCURRED — FAIL, it browned out
  bit 1 (0x2)     ARM frequency capped now — WARN
  bit 2 (0x4)     throttled now (hot) — FAIL if temp is also high
  bit 17/18       capping / throttling has occurred — WARN

Usage:
    python3 checks/check_power.py [--mock]
Exit: 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import Check, parse_args, run_cmd  # noqa: E402


def parse_throttled(raw: str) -> dict:
    """Parse ``throttled=0x50005`` into named flags. Raises ValueError."""
    value = int(raw.strip().split("=")[-1], 16)
    return {
        "raw": value,
        "under_voltage_now": bool(value & 0x1),
        "freq_capped_now": bool(value & 0x2),
        "throttled_now": bool(value & 0x4),
        "under_voltage_occurred": bool(value & 0x10000),
        "freq_capped_occurred": bool(value & 0x20000),
        "throttled_occurred": bool(value & 0x40000),
    }


def _vcgencmd(*args: str) -> str | None:
    rc, out, _ = run_cmd(["vcgencmd", *args], timeout=5)
    return out.strip() if rc == 0 else None


def main() -> int:
    args = parse_args("Check Pi power / throttling")
    chk = Check("power", args.mock)

    if args.mock:
        cases = [
            ("throttled=0x0", False, "clean"),
            ("throttled=0x1", True, "under-voltage NOW"),
            ("throttled=0x50000", True, "under-voltage + throttling occurred"),
            ("throttled=0x20000", False, "freq cap occurred only (warn)"),
        ]
        for raw, should_fail, note in cases:
            flags = parse_throttled(raw)
            bad = flags["under_voltage_now"] or flags["under_voltage_occurred"] \
                or flags["throttled_now"]
            chk.sub(f"parses {raw} -> {'FAIL' if should_fail else 'ok'} ({note})",
                    bad == should_fail, f"flags={flags}")
        chk.warn("servo jumper JP1 cannot be checked in software",
                 "on the HAT it must be on 1–2 (servo from USB-C); 2–3 "
                 "powers servos from the Pi — bench only, one servo, no load")
        return chk.finish()

    # --- real hardware -----------------------------------------------------
    raw = _vcgencmd("get_throttled")
    if raw is None:
        chk.skip("vcgencmd get_throttled", "vcgencmd not found — not a Pi, "
                 "or Raspberry Pi OS tools missing")
    else:
        try:
            flags = parse_throttled(raw)
        except ValueError:
            chk.sub("parse get_throttled output", False, f"got: {raw!r}")
            return chk.finish()
        chk.sub("no under-voltage now", not flags["under_voltage_now"],
                f"{raw} — fix: use the official 5V/3A supply; a phone "
                "charger sags under servo + speaker load")
        chk.sub("no under-voltage has occurred since boot",
                not flags["under_voltage_occurred"],
                f"{raw} — it browned out earlier; same fix, and check "
                "the USB-C cable (thin cables drop voltage)")
        if flags["freq_capped_now"] or flags["throttled_now"]:
            chk.warn("Pi is throttling right now",
                     f"{raw} — check temperature below")
        elif flags["freq_capped_occurred"] or flags["throttled_occurred"]:
            chk.warn("Pi has throttled since boot", raw)

    volts = _vcgencmd("measure_volts", "core")
    if volts:
        chk.sub("core voltage reads back", True, volts)
    temp = _vcgencmd("measure_temp")
    if temp:
        try:
            deg = float(temp.split("=")[1].replace("'C", ""))
            chk.sub("temperature below 80 C", deg < 80.0, temp)
        except (IndexError, ValueError):
            chk.sub("temperature reads back", True, temp)

    chk.warn("manual check: servo jumper JP1 (HAT PCB)",
             "must be on 1–2 (servo rail from USB-C). If it is on 2–3, "
             "servos draw from the Pi 5V pin — move it before running "
             "both servos under load (see pcb/README.md)")
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
