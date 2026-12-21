"""Run every module check in order and print a summary table.

Runs each ``check_*.py`` as a subprocess (so a crash in one check
cannot take down the others), collects PASS / FAIL / SKIP, and exits
0 only when nothing failed. Skips do not fail the run — a skipped
sub-check inside a passing module is still a PASS for that module,
and a whole module that prints ``STATUS: SKIP`` (e.g. the camera
check when no camera is configured in the v1 lite build) is reported
as SKIP, not PASS.

Usage:
    python3 checks/check_all.py [--mock] [--only oled,servos,...]
Exit: 0 = all modules PASS or SKIP, 1 = at least one module FAILED.
"""

from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _common import parse_args  # noqa: E402

CHECKS = ["oled", "servos", "camera", "mic", "speaker",
          "speech", "brain", "power", "smooth"]


def main() -> int:
    def extra(p):
        p.add_argument("--only", default="",
                       help="comma-separated subset, e.g. --only oled,servos")
    args = parse_args("Run all module checks", extra)
    wanted = [c.strip() for c in args.only.split(",") if c.strip()] \
        if args.only else CHECKS
    unknown = [c for c in wanted if c not in CHECKS]
    if unknown:
        print(f"unknown module(s): {unknown} — choose from: {', '.join(CHECKS)}")
        return 1

    checks_dir = os.path.dirname(os.path.abspath(__file__))
    results: list[tuple[str, str, int]] = []
    for name in wanted:
        script = os.path.join(checks_dir, f"check_{name}.py")
        cmd = [sys.executable, script] + (["--mock"] if args.mock else [])
        print(f"\n===== {name} =====")
        try:
            proc = subprocess.run(cmd, timeout=180, capture_output=True,
                                  text=True)
            rc = proc.returncode
            print(proc.stdout, end="")
            if proc.stderr:
                print(proc.stderr, end="", file=sys.stderr)
            output = proc.stdout
        except subprocess.TimeoutExpired:
            print(f"[FAIL] {name} — timed out after 180 s")
            rc = 1
            output = ""
        if rc != 0:
            status = "FAIL"
        elif "STATUS: SKIP" in output:
            status = "SKIP"
        else:
            status = "PASS"
        results.append((name, status, rc))

    print("\n===== summary =====")
    width = max(len(n) for n, _, _ in results)
    for name, status, _ in results:
        print(f"  {name:<{width}}  {status}")
    passed = sum(1 for _, s, _ in results if s == "PASS")
    skipped = [n for n, s, _ in results if s == "SKIP"]
    failed = [n for n, s, _ in results if s == "FAIL"]
    print(f"\n{passed}/{len(results)} modules passed"
          + (f", {len(skipped)} skipped: {', '.join(skipped)}"
             if skipped else "")
          + (f" — failed: {', '.join(failed)}" if failed else ""))
    if failed:
        print("Fix the failed module(s) first (see checks/README.md), "
              "then re-run: python3 checks/check_all.py"
              + (" --mock" if args.mock else ""))
        return 1
    if skipped:
        print("Skipped module(s) were not tested — see the module output "
              "above for why (e.g. camera is disabled in the v1 lite "
              "build; enable it with COMPANION_CAMERA_ENABLED=1).")
    print("All modules passed."
          + (" (mock mode — real-hardware verification still needs the Pi.)"
             if args.mock else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
