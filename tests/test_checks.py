"""Tests for the per-module check scripts (checks/).

Everything here runs in --mock mode (or on pure logic) — no Pi hardware,
no network, no API key. Each test runs the real check script as a
subprocess and asserts exit 0 + a PASS verdict line, plus unit tests
for the shared helpers in checks/_common.py and the power parser.

Run:  python3 -m pytest tests/test_checks.py -v
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "checks"))

import _common  # noqa: E402
from checks.check_power import parse_throttled  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
CHECKS_DIR = os.path.join(ROOT, "checks")


def _run_check(name: str, extra: list[str] | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, os.path.join(CHECKS_DIR, f"check_{name}.py"),
           "--mock"] + (extra or [])
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=120, cwd=ROOT)


# -- one test per module check (mock mode) ----------------------------------

def test_check_oled_mock_passes():
    r = _run_check("oled")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: oled (MOCK)" in r.stdout


def test_check_servos_mock_passes():
    r = _run_check("servos")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: servos (MOCK)" in r.stdout


def test_check_camera_mock_skips_when_disabled():
    # v1 default: no camera configured — the check SKIPs (exit 0), it
    # does not fail. check_all.py reports it as SKIP.
    r = _run_check("camera")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: camera (MOCK)" in r.stdout
    assert "[SKIP] camera disabled in config" in r.stdout
    assert "STATUS: SKIP" in r.stdout


def test_check_camera_mock_passes_when_enabled():
    # With a camera configured, the mock check exercises the real
    # capture/detect/track math and passes.
    env = dict(os.environ)
    env["COMPANION_CAMERA_ENABLED"] = "1"
    r = subprocess.run([sys.executable,
                        os.path.join(CHECKS_DIR, "check_camera.py"),
                        "--mock"],
                       capture_output=True, text=True, timeout=120,
                       cwd=ROOT, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: camera (MOCK)" in r.stdout
    assert "STATUS: SKIP" not in r.stdout
    assert "synthetic frame is 320x240" in r.stdout


def test_check_mic_mock_passes():
    r = _run_check("mic")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: mic (MOCK)" in r.stdout


def test_check_speaker_mock_passes():
    r = _run_check("speaker")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: speaker (MOCK)" in r.stdout


def test_check_speech_mock_passes():
    r = _run_check("speech")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: speech (MOCK)" in r.stdout


def test_check_brain_mock_passes():
    # No API key in the test env: brain check must still PASS (WARN only).
    env = dict(os.environ)
    env.pop("COMPANION_LLM_API_KEY", None)
    r = subprocess.run([sys.executable,
                        os.path.join(CHECKS_DIR, "check_brain.py"), "--mock"],
                       capture_output=True, text=True, timeout=120,
                       cwd=ROOT, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: brain (MOCK)" in r.stdout
    assert "no API key" in r.stdout


def test_check_power_mock_passes():
    r = _run_check("power")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS: power (MOCK)" in r.stdout


def test_check_all_mock_passes():
    r = subprocess.run([sys.executable,
                        os.path.join(CHECKS_DIR, "check_all.py"), "--mock"],
                       capture_output=True, text=True, timeout=300, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    # 8 pass + camera SKIPs (v1 lite build has no camera configured).
    assert "8/9 modules passed, 1 skipped: camera" in r.stdout
    for name in ("oled", "servos", "camera", "mic", "speaker",
                 "speech", "brain", "power"):
        assert name in r.stdout


def test_check_all_camera_enabled_passes_all_nine():
    # With a camera configured, all 9 modules pass and none skip.
    env = dict(os.environ)
    env["COMPANION_CAMERA_ENABLED"] = "1"
    r = subprocess.run([sys.executable,
                        os.path.join(CHECKS_DIR, "check_all.py"), "--mock"],
                       capture_output=True, text=True, timeout=300,
                       cwd=ROOT, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "9/9 modules passed" in r.stdout
    assert "STATUS: SKIP" not in r.stdout


def test_check_all_only_subset():
    r = subprocess.run([sys.executable,
                        os.path.join(CHECKS_DIR, "check_all.py"), "--mock",
                        "--only", "oled,power"],
                       capture_output=True, text=True, timeout=120, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "2/2 modules passed" in r.stdout


def test_check_all_rejects_unknown_module():
    r = subprocess.run([sys.executable,
                        os.path.join(CHECKS_DIR, "check_all.py"), "--mock",
                        "--only", "nope"],
                       capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert r.returncode == 1


# -- shared helpers ----------------------------------------------------------

def test_wav_tone_stats_and_freq(tmp_path):
    path = str(tmp_path / "tone.wav")
    _common.make_tone_wav(path, freq=440.0, duration_s=1.0)
    stats = _common.wav_stats(path)
    assert stats["samples"] == 16000
    assert stats["rms"] > 0.2
    assert stats["clipping"] == 0.0
    assert abs(_common.estimate_tone_freq(path) - 440) < 30


def test_wav_silence_has_zero_rms(tmp_path):
    path = str(tmp_path / "silent.wav")
    _common.make_tone_wav(path, freq=440.0, duration_s=0.5, amplitude=0.0)
    assert _common.wav_stats(path)["rms"] == 0.0


def test_check_runner_exit_codes():
    chk = _common.Check("unit", mock=True)
    chk.sub("passing sub-check", True)
    assert chk.finish() == 0
    chk2 = _common.Check("unit", mock=True)
    chk2.sub("failing sub-check", False, "boom")
    assert chk2.finish() == 1
    chk3 = _common.Check("unit", mock=True)
    chk3.skip("skipped sub-check", "not applicable")
    assert chk3.finish() == 0  # skips do not fail the run


# -- power parser ------------------------------------------------------------

def test_parse_throttled_clean():
    f = parse_throttled("throttled=0x0")
    assert not f["under_voltage_now"] and not f["under_voltage_occurred"]


def test_parse_throttled_under_voltage_now():
    f = parse_throttled("throttled=0x1")
    assert f["under_voltage_now"]


def test_parse_throttled_under_voltage_occurred():
    f = parse_throttled("throttled=0x50000")
    assert f["under_voltage_occurred"] and f["throttled_occurred"]
    assert not f["under_voltage_now"]


def test_parse_throttled_bad_input():
    import pytest
    with pytest.raises(ValueError):
        parse_throttled("throttled=not-a-number")
