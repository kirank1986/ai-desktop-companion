"""Shared helpers for the per-module check scripts.

Every ``check_*.py`` script is standalone: run it from the repo root
(or from anywhere) as ``python3 checks/check_oled.py [--mock]``.
It prints one line per sub-check (``[PASS]`` / ``[FAIL]`` / ``[SKIP]`` /
``[WARN]``), a final verdict line, and exits 0 on PASS, 1 on FAIL.

Rules every check follows:
* ``--mock`` simulates the hardware on a host with no Pi — it still
  exercises the real logic (rendering, clamping, parsing, file I/O).
* Without ``--mock`` the script tries the real hardware first and
  only reports SKIP for a sub-check it genuinely cannot run.
* No check ever needs a network connection, except ``check_brain.py
  --live`` (opt-in, see that script).
"""

from __future__ import annotations

import argparse
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import wave

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CHECKS_DIR)
OUTPUT_DIR = os.path.join(CHECKS_DIR, "output")


def add_project_root() -> None:
    """Make ``pi.*`` importable no matter where the script is run from."""
    for p in (CHECKS_DIR, PROJECT_ROOT):
        if p not in sys.path:
            sys.path.insert(0, p)


def output_dir() -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return OUTPUT_DIR


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

def is_pi() -> bool:
    """True when running on a Raspberry Pi (any model)."""
    try:
        with open("/proc/device-tree/model", errors="ignore") as f:
            return "Raspberry Pi" in f.read()
    except OSError:
        return False


def which(cmd: str) -> str | None:
    return shutil.which(cmd)


def run_cmd(argv: list[str], timeout: float = 10.0) -> tuple[int, str, str]:
    """Run a command; return (returncode, stdout, stderr). -1 on failure."""
    try:
        proc = subprocess.run(argv, capture_output=True, text=True,
                              timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return -1, "", f"command not found: {argv[0]}"
    except subprocess.TimeoutExpired:
        return -1, "", f"command timed out after {timeout}s: {' '.join(argv)}"


def parse_args(description: str, extra=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--mock", action="store_true",
                   help="simulate the hardware (host without a Pi)")
    if extra is not None:
        extra(p)
    return p.parse_args()


# ---------------------------------------------------------------------------
# Check runner — collects sub-check results, prints a verdict, exit code
# ---------------------------------------------------------------------------

class Check:
    """One module check: a list of named sub-checks + a final verdict."""

    def __init__(self, name: str, mock: bool):
        self.name = name
        self.mock = mock
        self.failures = 0
        self.skipped = 0
        self.warnings = 0

    def sub(self, label: str, ok: bool, detail: str = "") -> bool:
        """Record one sub-check. Returns ``ok`` so callers can branch."""
        tag = "PASS" if ok else "FAIL"
        if not ok:
            self.failures += 1
        print(f"[{tag}] {label}" + (f" — {detail}" if detail else ""))
        return ok

    def warn(self, label: str, detail: str = "") -> None:
        self.warnings += 1
        print(f"[WARN] {label}" + (f" — {detail}" if detail else ""))

    def skip(self, label: str, detail: str = "") -> None:
        self.skipped += 1
        print(f"[SKIP] {label}" + (f" — {detail}" if detail else ""))

    def finish(self) -> int:
        """Print the verdict line and return the process exit code."""
        mode = "MOCK" if self.mock else "HARDWARE"
        if self.failures:
            print(f"FAIL: {self.name} ({mode}) — {self.failures} sub-check(s) "
                  f"failed, {self.skipped} skipped, {self.warnings} warning(s)")
            return 1
        print(f"PASS: {self.name} ({mode}) — all sub-checks passed "
              f"({self.skipped} skipped, {self.warnings} warning(s))")
        return 0


# ---------------------------------------------------------------------------
# Test audio (stdlib only — no mic / speaker / numpy needed)
# ---------------------------------------------------------------------------

def make_tone_wav(path: str, freq: float = 440.0, duration_s: float = 1.0,
                  sample_rate: int = 16000, amplitude: float = 0.5,
                  noise: float = 0.0, seed: int = 42) -> str:
    """Write a mono 16-bit WAV: a sine tone (+ optional noise)."""
    rng = random.Random(seed)
    n = int(duration_s * sample_rate)
    frames = bytearray()
    for i in range(n):
        t = i / sample_rate
        v = amplitude * math.sin(2 * math.pi * freq * t)
        if noise:
            v += rng.uniform(-noise, noise)
        v = max(-1.0, min(1.0, v))
        frames += struct.pack("<h", int(v * 32767))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(bytes(frames))
    return path


def wav_stats(path: str) -> dict:
    """RMS / peak / clipping stats for a mono 16-bit WAV file."""
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
        rate = w.getframerate()
    samples = struct.unpack(f"<{len(raw) // 2}h", raw)
    if not samples:
        return {"samples": 0, "rms": 0.0, "peak": 0.0, "clipping": 0.0,
                "duration_s": 0.0, "sample_rate": rate}
    peak = max(abs(s) for s in samples) / 32768.0
    rms = math.sqrt(sum((s / 32768.0) ** 2 for s in samples) / len(samples))
    clipped = sum(1 for s in samples if abs(s) >= 32760) / len(samples)
    return {"samples": len(samples), "rms": rms, "peak": peak,
            "clipping": clipped, "duration_s": len(samples) / rate,
            "sample_rate": rate}


def estimate_tone_freq(path: str) -> float:
    """Rough dominant frequency via zero crossings (sine tones only)."""
    with wave.open(path, "rb") as w:
        raw = w.readframes(w.getnframes())
        rate = w.getframerate()
    samples = struct.unpack(f"<{len(raw) // 2}h", raw)
    if len(samples) < 100:
        return 0.0
    crossings = sum(1 for a, b in zip(samples, samples[1:])
                    if (a < 0) != (b < 0))
    return crossings * rate / (2 * len(samples))
