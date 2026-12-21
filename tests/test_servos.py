"""Tests for the pan-tilt head against mock servos — no hardware needed.

Checks clamping, centring, gestures and the face-follow entry point
(``look_at``). Run:  python3 -m pytest tests/ -v
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pi import config  # noqa: E402
from pi.servos import Head, MockServo  # noqa: E402


def make_head() -> Head:
    return Head(hardware=False)


def test_centres_on_start():
    head = make_head()
    assert head.pan == config.PAN_CENTER_DEG
    assert head.tilt == config.TILT_CENTER_DEG


def test_pan_tilt_clamped_to_limits():
    head = make_head()
    head.set_pan(500)
    assert head.pan == config.PAN_LIMIT_DEG
    head.set_pan(-500)
    assert head.pan == -config.PAN_LIMIT_DEG
    head.set_tilt(500)
    assert head.tilt == config.TILT_LIMIT_DEG
    head.set_tilt(-500)
    assert head.tilt == -config.TILT_LIMIT_DEG


def test_move_by_is_relative():
    head = make_head()
    head.move_by(10, -5)
    assert head.pan == config.PAN_CENTER_DEG + 10
    assert head.tilt == config.TILT_CENTER_DEG - 5


def test_look_at_maps_to_full_range():
    head = make_head()
    head.look_at(1.0, 0.5)  # face at right, slightly above centre
    assert head.pan == config.PAN_LIMIT_DEG
    assert head.tilt == config.TILT_CENTER_DEG - config.TILT_LIMIT_DEG // 2
    head.look_at(0.0, 0.0)
    assert head.pan == config.PAN_CENTER_DEG
    # Extreme input clamps instead of over-driving the servo.
    head.look_at(1.0, 1.0)
    assert head.tilt == -config.TILT_LIMIT_DEG


def test_gestures_return_to_centre():
    head = make_head()
    head.nod(times=1, delay=0)
    assert head.tilt == config.TILT_CENTER_DEG
    head.shake(times=1, delay=0)
    assert head.pan == config.PAN_CENTER_DEG


def test_mock_records_commands():
    servo = MockServo("pan")
    servo.set_angle(30)
    servo.set_angle(-10)
    assert servo.commands == [30, -10]
    assert servo.angle == -10
