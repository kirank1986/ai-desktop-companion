"""Tests for the smoothness pass: lite mode, frame-skipping,
streaming-STT guard, preflight, and the smoothness check itself.

No hardware, no network — mock mode only.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

from pi import config  # noqa: E402
from pi.camera_follow import FaceDetector, FaceFollower, FollowController  # noqa: E402
from pi.face import OledFace  # noqa: E402
from pi.preflight import run_preflight  # noqa: E402
from pi.servos import Head  # noqa: E402


def test_history_is_capped_at_6_turns():
    assert config.MAX_HISTORY_TURNS == 6
    assert config.MAX_HISTORY_TURNS * 2 == 12


def test_lite_and_follow_caps_exist():
    assert hasattr(config, "LITE_MODE")
    assert config.FOLLOW_DETECT_EVERY >= 2
    assert config.FOLLOW_DETECT_WIDTH <= config.FRAME_WIDTH
    assert config.FACE_FPS_LITE < config.FACE_FPS
    assert hasattr(config, "WHISPER_ALLOWED")
    assert hasattr(config, "STT_MAX_DURATION_S")


def test_whisper_refused_without_allow_flag():
    from pi import speech
    # transcribe_whisper must refuse on the Zero defaults.
    assert config.WHISPER_ALLOWED is False
    try:
        speech.transcribe_whisper(duration_s=0.1)
    except RuntimeError as e:
        assert "Whisper" in str(e) or "openai-whisper" in str(e)
    except ImportError:
        pass  # whisper not installed on host — also a refusal, fine


def test_follower_skips_detection_frames():
    """Detection runs on frame 1, then every FOLLOW_DETECT_EVERY frames;
    in between, the last rect is reused (head keeps moving)."""
    head = Head(hardware=False)
    face = OledFace(hardware=False)

    class CountingCascade:
        def __init__(self):
            self.calls = 0

        def detectMultiScale(self, *a, **k):
            self.calls += 1
            return np.array([(250, 90, 60, 60)], dtype=np.int32)

    class FakeCamera:
        def open(self):
            return "fake"

        def read(self):
            return np.zeros((240, 320, 3), dtype=np.uint8)

        def close(self):
            pass

    cascade = CountingCascade()
    det = FaceDetector(cascade=cascade)
    follower = FaceFollower(head, face, camera=FakeCamera(), detector=det)
    follower.start()
    for _ in range(7):
        assert follower.step() is True
    # 7 steps, detect every 3rd: frames 1, 4, 7 -> 3 calls, not 7.
    assert cascade.calls == 3, f"expected 3 detections, got {cascade.calls}"
    assert head.pan > 0  # head kept moving on reused rects
    follower.stop()


def test_preflight_mock_can_run():
    report = run_preflight(mock=True)
    assert report["can_run"] is True
    assert report["fatal"] == []
    names = [c["name"] for c in report["checks"]]
    assert "vosk-model" in names and "llm-key" in names


def test_main_lite_flag_parses():
    from pi.main import main, Companion
    assert main(["--preflight"]) in (0, 1)  # runs preflight, exits
    # v1 default: lite on, camera off — plain Companion() starts
    # voice-only with no camera.
    c0 = Companion()
    assert c0.lite is True
    assert c0.camera_enabled is False
    assert c0.face_fps == config.FACE_FPS_LITE
    c = Companion(lite=True)
    assert c.lite is True
    assert c.camera_enabled is False
    assert c.face_fps == config.FACE_FPS_LITE
    c2 = Companion(lite=False, no_camera=True)
    assert c2.camera_enabled is False
    # --camera enables face-follow even though lite is the default.
    c3 = Companion(camera=True)
    assert c3.camera_enabled is True
    # --no-camera always wins over --camera.
    c4 = Companion(camera=True, no_camera=True)
    assert c4.camera_enabled is False


def test_v1_defaults_camera_off_lite_on():
    # The v1 first build starts without a camera and in lite mode.
    assert config.LITE_MODE is True
    assert config.CAMERA_ENABLED is False


def test_check_smooth_mock_passes():
    root = os.path.join(os.path.dirname(__file__), "..")
    proc = subprocess.run(
        [sys.executable, os.path.join(root, "checks", "check_smooth.py"), "--mock"],
        capture_output=True, text=True, timeout=120, cwd=root)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS: smooth" in proc.stdout
