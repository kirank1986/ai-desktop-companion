"""Tests for face-follow: tracking math + detector + follower wiring.

No camera, no OpenCV, no hardware — the controller is pure Python, the
detector is exercised through an injected fake cascade, and the follower
through a fake camera. Run:  python3 -m pytest tests/ -v
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

from pi.camera_follow import FaceDetector, FaceFollower, FollowController  # noqa: E402
from pi.face import OledFace  # noqa: E402
from pi.servos import Head  # noqa: E402

W, H = 320, 240


def centre_face():
    return (W // 2 - 30, H // 2 - 30, 60, 60)


def test_no_face_returns_none():
    assert FollowController(W, H).update(None) is None


def test_centred_face_means_no_movement():
    move = FollowController(W, H).update(centre_face())
    assert move is not None
    d_pan, d_tilt, look_x, look_y = move
    assert d_pan == 0 and d_tilt == 0
    assert look_x == 0 and look_y == 0


def test_face_on_the_right_pans_right():
    rect = (W - 70, H // 2 - 30, 60, 60)  # face at right edge
    d_pan, d_tilt, look_x, _ = FollowController(W, H).update(rect)
    assert d_pan > 0
    assert look_x > 0


def test_face_on_the_left_pans_left():
    rect = (10, H // 2 - 30, 60, 60)  # face at left edge
    d_pan, _, look_x, _ = FollowController(W, H).update(rect)
    assert d_pan < 0
    assert look_x < 0


def test_face_high_tilts_up():
    rect = (W // 2 - 30, 10, 60, 60)  # face near top of frame
    _, d_tilt, _, look_y = FollowController(W, H).update(rect)
    assert d_tilt > 0   # positive tilt = look up
    assert look_y < 0


def test_dead_zone_ignores_small_offsets():
    rect = (W // 2 - 30 + 5, H // 2 - 30, 60, 60)  # 5 px off centre
    d_pan, d_tilt, _, _ = FollowController(W, H, dead_zone_px=12).update(rect)
    assert d_pan == 0 and d_tilt == 0


def test_smoothing_scales_movement():
    rect = (W - 70, H // 2 - 30, 60, 60)
    fast = FollowController(W, H, smoothing=1.0).update(rect)[0]
    slow = FollowController(W, H, smoothing=0.25).update(rect)[0]
    assert fast > slow > 0
    assert abs(slow - fast * 0.25) < 1e-9


class FakeCascade:
    """Stand-in for cv2.CascadeClassifier returning canned rects."""

    def __init__(self, rects):
        self._rects = rects

    def detectMultiScale(self, *args, **kwargs):
        return np.array(self._rects, dtype=np.int32)


def test_detector_picks_largest_face():
    det = FaceDetector(cascade=FakeCascade([(10, 10, 40, 40),
                                            (100, 50, 90, 90)]))
    assert det.detect(np.zeros((H, W, 3), dtype=np.uint8)) == (100, 50, 90, 90)


def test_detector_none_when_no_face():
    det = FaceDetector(cascade=FakeCascade([]))
    assert det.detect(np.zeros((H, W, 3), dtype=np.uint8)) is None


class FakeCamera:
    """Yields a fixed frame; records open/close."""

    def __init__(self):
        self.opened = False

    def open(self):
        self.opened = True
        return "fake"

    def read(self):
        return np.zeros((H, W, 3), dtype=np.uint8)

    def close(self):
        self.opened = False


def test_follower_step_moves_head_and_eyes():
    head = Head(hardware=False)
    face = OledFace(hardware=False)
    cam = FakeCamera()
    det = FaceDetector(cascade=FakeCascade([(W - 70, H // 2 - 30, 60, 60)]))
    follower = FaceFollower(head, face, camera=cam, detector=det)
    assert follower.start() == "fake"
    assert follower.step() is True
    assert follower.tracking is True
    assert head.pan > 0  # head turned toward the face on the right
    assert face.look[0] > 0  # pupils turned the same way
    follower.stop()
    assert cam.opened is False


def test_follower_holds_when_face_lost():
    head = Head(hardware=False)
    face = OledFace(hardware=False)
    cam = FakeCamera()
    det = FaceDetector(cascade=FakeCascade([]))
    follower = FaceFollower(head, face, camera=cam, detector=det)
    follower.start()
    assert follower.step() is False
    assert follower.tracking is False
    assert head.pan == 0  # head holds position, doesn't wander
    follower.stop()
