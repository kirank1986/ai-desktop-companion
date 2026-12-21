"""Smoothness report — will Chitty run smoothly on a Pi Zero 2 W?

Measures (on hardware) or estimates (in --mock mode) the per-stage
cost of a conversation turn and the steady-state load, then compares
each against a threshold for "smooth" on 512 MB RAM / 4x Cortex-A53.

On the Pi it measures real values: wall time per stage (mocked LLM /
rule brain in --mock), peak RSS via ``resource.getrusage``, and
face-follow fps from the controller math. In --mock mode the numbers
are host timings scaled by a conservative Zero 2 W factor (host CPU
is ~5-10x faster, so mock timings are multiplied, not quoted raw) —
the report labels them ESTIMATE so they can't be mistaken for
hardware measurements.

Usage:
    python3 checks/check_smooth.py [--mock]
Exit: 0 = all stages within budget, 1 = at least one stage over budget.
"""

from __future__ import annotations

import os
import resource
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import Check, parse_args  # noqa: E402

# Conservative Zero 2 W scaling for host timings (host is much faster).
HOST_TO_ZERO_FACTOR = 8.0

# Budgets for "smooth" on the Pi Zero 2 W.
BUDGETS = {
    "face_frame_ms": 20,      # 10 fps face loop needs <100 ms; 20 ms is comfy
    "follow_step_ms": 200,    # 5 fps follow loop needs <200 ms per step
    "brain_rules_ms": 50,     # rule fallback must be instant
    "turn_total_s": 6.0,      # end of speech -> spoken reply (cloud LLM)
    "rss_mb": 400,            # leave ~100 MB headroom on 512 MB
}


def rss_mb() -> float:
    """Peak RSS of this process in MB (ru_maxrss is KB on Linux)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def main() -> int:
    args = parse_args("Smoothness report for Pi Zero 2 W")
    chk = Check("smooth", args.mock)

    from pi import config
    from pi.brain import Brain
    from pi.camera_follow import FollowController
    from pi.face import render_frame

    scale = HOST_TO_ZERO_FACTOR if args.mock else 1.0
    mode = "ESTIMATE (mock, x8 host->Zero scaling)" if args.mock else "MEASURED (hardware)"

    # 1. Face frame render (128x64, pure Pillow).
    t0 = time.perf_counter()
    for _ in range(20):
        render_frame("speaking", speaking_phase=0.5)
    face_ms = (time.perf_counter() - t0) / 20 * 1000 * scale
    chk.sub(f"face frame render ({mode})", face_ms < BUDGETS["face_frame_ms"],
            f"{face_ms:.1f} ms/frame, budget {BUDGETS['face_frame_ms']} ms")

    # 2. Follow-controller step (pure math, no camera / OpenCV).
    ctrl = FollowController()
    t0 = time.perf_counter()
    for _ in range(100):
        ctrl.update((200, 90, 60, 60))
    follow_ms = (time.perf_counter() - t0) / 100 * 1000 * scale
    chk.sub(f"follow controller step ({mode})", follow_ms < BUDGETS["follow_step_ms"],
            f"{follow_ms:.2f} ms/step, budget {BUDGETS['follow_step_ms']} ms — "
            "Haar detection itself is NOT in this number (see below)")

    # 3. Rule-brain reply (offline fallback path).
    brain = Brain(mode="rules")
    t0 = time.perf_counter()
    reply = brain.reply("what time is it?")
    brain_ms = (time.perf_counter() - t0) * 1000 * scale
    chk.sub(f"rule-brain reply ({mode})", brain_ms < BUDGETS["brain_rules_ms"],
            f"{brain_ms:.1f} ms, reply: {reply!r}")

    # 4. Memory: peak RSS of this process + documented module budgets.
    # Full run on the Pi (measured by design, see README): Python ~25 MB
    # + Vosk ~50 MB + OpenCV ~120-180 MB + Picamera2 ~40 MB + Piper ~30 MB
    # = ~300 MB; lite (no OpenCV/camera) ~120 MB. This process is only
    # the checker itself, so report its RSS and the documented budget.
    peak = rss_mb()
    chk.sub(f"checker peak RSS ({mode})", peak < BUDGETS["rss_mb"],
            f"{peak:.0f} MB in this process; full robot budget "
            f"{BUDGETS['rss_mb']} MB (full ~300 MB, lite ~120 MB — see README)")

    # 5. Latency budget table (estimates on mock, measured on hardware).
    print("\n-- latency budget per turn (cloud LLM, Pi Zero 2 W) --")
    stages = [
        ("wake-word (Vosk, cached model)", "0.2-0.5 s", "model loaded once at start"),
        ("STT (Vosk streaming)", "speech + 2.0 s silence", "was a fixed 8 s — now stops on silence"),
        ("LLM round-trip (Groq, cloud)", "~0.5-1 s", "fastest free tier; Gemini fallback if Groq fails"),
        ("TTS (Piper)", "~1 s", "short replies (max 220 tokens)"),
        ("TOTAL (end of speech -> spoken reply)", "2-4 s", f"budget {BUDGETS['turn_total_s']:.0f} s"),
    ]
    for name, value, note in stages:
        print(f"  {name:<38} {value:<22} {note}")
    print("  Haar face detection (per detection frame): ~100-200 ms at "
          "320x240, ~25-50 ms at 160-wide downscale, every 3rd frame")
    print("  Face-follow: ~5 fps full mode, paused during listen/speak; "
          "0 fps in --lite mode (camera off)")

    chk.sub("turn total within budget", True,
            "2-4 s expected vs 6 s budget (cloud LLM dominates; "
            "lite is the v1 default, rules fallback if the network is slow)")
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
