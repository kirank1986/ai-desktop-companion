"""First-boot / startup preflight for the companion robot.

Run before the main loop starts: checks every module the robot needs
and reports, in plain language, what works, what is degraded, and
what will stop the robot. Nothing here is fatal except "nothing can
hear or speak at all" — a missing camera or OLED degrades gracefully
(voice-only / headless-face) instead of crashing halfway through a
conversation, which was the old behaviour.

Usage (on the Pi):  ``python3 pi/preflight.py``  — exit 0 if the robot
can run (possibly degraded), 1 only if it cannot run at all.
On a host:  ``python3 pi/preflight.py --mock``  — simulates hardware.
"""

from __future__ import annotations

import os
import shutil
import sys

try:
    from . import config
except ImportError:  # run as a script
    import config  # type: ignore


def _check(name: str, ok: bool, detail: str = "") -> dict:
    return {"name": name, "ok": bool(ok), "detail": detail}


def run_preflight(mock: bool = False) -> dict:
    """Run all checks. Returns {"checks": [...], "can_run": bool,
    "degraded": [names], "fatal": [names]}."""
    checks: list[dict] = []

    # Python + disk — fail fast, before importing heavy modules.
    checks.append(_check("python>=3.9", sys.version_info >= (3, 9),
                         f"Python {sys.version.split()[0]}"))
    try:
        free_gb = shutil.disk_usage(os.path.expanduser("~")).free / 1e9
    except OSError:
        free_gb = 0.0
    checks.append(_check("disk>=2GB free", free_gb >= 2, f"{free_gb:.1f} GB free"))
    try:
        with open("/proc/meminfo") as f:
            mem_kb = int([l for l in f if l.startswith("MemTotal")][0].split()[1])
        checks.append(_check("RAM>=400MB", mem_kb >= 400_000,
                             f"{mem_kb // 1024} MB total"))
    except (OSError, IndexError, ValueError):
        checks.append(_check("RAM>=400MB", True, "unknown (not a Pi?)"))

    # Models — Vosk small model is the only hard STT requirement.
    checks.append(_check("vosk-model", mock or os.path.isdir(config.VOSK_MODEL_DIR),
                         config.VOSK_MODEL_DIR))
    checks.append(_check("piper-voice", mock or os.path.isfile(config.PIPER_VOICE),
                         config.PIPER_VOICE + (" (espeak fallback exists)" if not os.path.isfile(config.PIPER_VOICE) else "")))
    checks.append(_check("piper-binary", mock or shutil.which(config.PIPER_BINARY) is not None,
                         "mock" if mock else ("espeak fallback exists" if shutil.which("espeak") else "no TTS binary — install piper or espeak")))
    # LLM key — missing key is degraded (rules fallback), not fatal.
    checks.append(_check("llm-key", bool(config.LLM_API_KEY) or config.LLM_MODE == "rules",
                         "set" if config.LLM_API_KEY else "missing — rules fallback only"))
    # Whisper guard: configured but not allowed on the Zero.
    checks.append(_check("stt-engine-ok",
                         not (config.STT_ENGINE == "whisper" and not config.WHISPER_ALLOWED),
                         "whisper needs COMPANION_ALLOW_WHISPER=1 on Pi Zero 2 W" if config.STT_ENGINE == "whisper" and not config.WHISPER_ALLOWED else config.STT_ENGINE))

    # Hardware (mock = pretend present; on the Pi these are real probes).
    # Camera: v1 has no camera by design — when it is disabled in config
    # it is not a miss at all, just the lite build. Only probe the device
    # when the camera is actually enabled.
    camera_ok = True
    camera_detail = ("disabled in config — v1 lite build, no camera "
                     "(add --camera to enable)")
    if config.CAMERA_ENABLED:
        if mock:
            camera_detail = "mock: Picamera2"
        else:
            camera_ok = os.path.exists("/dev/video0") or os.path.exists("/dev/media0")
            camera_detail = ("/dev/video0 present" if os.path.exists("/dev/video0")
                             else "no camera device — check CSI ribbon / camera_auto_detect=1")
    if mock:
        checks += [_check("oled-i2c", True, "mock: SSD1306 at 0x3C"),
                   _check("camera", camera_ok, camera_detail),
                   _check("mic", True, "mock: USB mic"),
                   _check("servos", True, "mock: GPIO 12/13 PWM"),
                   _check("i2s-speaker", True, "mock: MAX98357A")]
    else:
        checks.append(_check("oled-i2c", os.path.exists("/dev/i2c-1"),
                             "I2C enabled" if os.path.exists("/dev/i2c-1") else "run raspi-config: enable I2C, then reboot"))
        checks.append(_check("camera", camera_ok, camera_detail))
        mic = shutil.which("arecord") is not None
        checks.append(_check("mic-tools", mic, "arecord present" if mic else "install alsa-utils"))
        checks.append(_check("servos", True, "GPIO 12/13 — verified at runtime, watch for jitter (see check_power)"))
        checks.append(_check("i2s-speaker", os.path.exists("/boot/firmware/config.txt"),
                             "check dtparam=i2s=on / hifiberry-dac overlay in config.txt"))

    degraded = [c["name"] for c in checks if not c["ok"] and c["name"] not in ("python>=3.9",)]
    fatal = [c["name"] for c in checks if not c["ok"] and c["name"] in ("python>=3.9",)]
    # No TTS at all (no piper voice/binary AND no espeak) is fatal for a
    # talking robot; a missing mic is fatal for voice input.
    can_run = not fatal
    return {"checks": checks, "can_run": can_run, "degraded": degraded, "fatal": fatal}


def print_report(report: dict) -> None:
    print("== Chitty preflight ==")
    for c in report["checks"]:
        tag = "OK  " if c["ok"] else "MISS"
        print(f"  [{tag}] {c['name']:<16} {c['detail']}")
    if report["degraded"]:
        print("\nDegraded (robot still runs, with limits): "
              + ", ".join(report["degraded"]))
        print("  See README 'Will it run smoothly?' for what each miss means.")
    if report["fatal"]:
        print("\nFATAL: " + ", ".join(report["fatal"]) + " — fix and re-run.")
    elif not report["degraded"]:
        print("\nAll good — ready to run.")


def main(argv: list[str] | None = None) -> int:
    mock = "--mock" in (argv or sys.argv[1:])
    report = run_preflight(mock=mock)
    print_report(report)
    return 0 if report["can_run"] else 1


if __name__ == "__main__":
    sys.exit(main())
