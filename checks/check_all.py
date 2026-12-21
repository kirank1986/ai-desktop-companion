"""Run every module check in order and print a summary table.

Runs each ``check_*.py`` as a subprocess (so a crash in one check
cannot take down the others), collects PASS / FAIL / SKIP, and exits
0 only when nothing failed. Skips do not fail the run — a skipped
sub-check inside a passing module is still a PASS for that module.

Usage:
    python3 checks/check_all.py [--mock] [--only oled,servos,...]
Exit: 0 = all modules PASS, 1 = at least one module FAILED.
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
            proc = subprocess.run(cmd, timeout=180)
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            print(f"[FAIL] {name} — timed out after 180 s")
            rc = 1
        status = "PASS" if rc == 0 else "FAIL"
        results.append((name, status, rc))

    print("\n===== summary =====")
    width = max(len(n) for n, _, _ in results)
    for name, status, _ in results:
        print(f"  {name:<{width}}  {status}")
    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = [n for n, s, _ in results if s == "FAIL"]
    print(f"\n{passed}/{len(results)} modules passed"
          + (f" — failed: {', '.join(failed)}" if failed else ""))
    if failed:
        print("Fix the failed module(s) first (see checks/README.md), "
              "then re-run: python3 checks/check_all.py"
              + (" --mock" if args.mock else ""))
        return 1
    print("All modules passed."
          + (" (mock mode — real-hardware verification still needs the Pi.)"
             if args.mock else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
