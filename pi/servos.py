"""Pan-tilt head: 2x SG90 servos on the Pi's hardware PWM pins.

Hardware: ``gpiozero.AngularServo`` on GPIO 12 (pan, PWM0) and GPIO 13
(tilt, PWM1). Software PWM would also work, but hardware PWM has less
jitter — and these pins exist precisely for this.

On a host without GPIO, or when ``gpiozero`` is missing, the driver
falls back to :class:`MockServo`, which records every command. That is
what the tests use, and what ``--test`` on the Pi uses before real
hardware is wired. Importing this module never touches hardware.
"""

from __future__ import annotations

import argparse
import time

try:
    from . import config
except ImportError:  # run as a script: python3 pi/servos.py
    import config  # type: ignore


def _clamp(value: float, limit: float) -> float:
    return max(-limit, min(limit, value))


class MockServo:
    """Records angle commands; used on hosts and in tests."""

    def __init__(self, name: str):
        self.name = name
        self.angle: float | None = None
        self.commands: list[float] = []

    def set_angle(self, angle: float) -> None:
        self.angle = angle
        self.commands.append(angle)

    def detach(self) -> None:
        self.angle = None


class GpioServo:
    """One SG90 on a hardware PWM pin via gpiozero."""

    def __init__(self, pin: int, name: str):
        from gpiozero import AngularServo
        self.name = name
        self._servo = AngularServo(
            pin, min_angle=-90, max_angle=90,
            min_pulse_width=0.0005, max_pulse_width=0.0025,
        )
        self.angle: float | None = None

    def set_angle(self, angle: float) -> None:
        self._servo.angle = angle
        self.angle = angle

    def detach(self) -> None:
        self._servo.detach()
        self.angle = None


class Head:
    """The pan-tilt head. All angles in degrees, 0 = facing forward."""

    def __init__(self, hardware: bool | None = None):
        if hardware is None:
            hardware = True
        self._hardware = hardware
        self.pan = config.PAN_CENTER_DEG
        self.tilt = config.TILT_CENTER_DEG
        if hardware:
            try:
                self._pan_servo = GpioServo(config.PAN_SERVO_PIN, "pan")
                self._tilt_servo = (GpioServo(config.TILT_SERVO_PIN, "tilt")
                                    if config.TILT_ENABLED else MockServo("tilt"))
            except Exception as e:
                print(f"[servos] GPIO unavailable ({e}); using mock servos.")
                self._pan_servo = MockServo("pan")
                self._tilt_servo = MockServo("tilt")
        else:
            self._pan_servo = MockServo("pan")
            self._tilt_servo = MockServo("tilt")
        self.center()

    # -- primitives ---------------------------------------------------------
    def set_pan(self, angle: float) -> None:
        self.pan = _clamp(angle, config.PAN_LIMIT_DEG)
        self._pan_servo.set_angle(self.pan)

    def set_tilt(self, angle: float) -> None:
        if not config.TILT_ENABLED:
            return
        self.tilt = _clamp(angle, config.TILT_LIMIT_DEG)
        self._tilt_servo.set_angle(self.tilt)

    def move_by(self, d_pan: float, d_tilt: float) -> None:
        """Relative move (what face-follow calls every frame)."""
        self.set_pan(self.pan + d_pan)
        self.set_tilt(self.tilt + d_tilt)

    def center(self) -> None:
        self.set_pan(config.PAN_CENTER_DEG)
        self.set_tilt(config.TILT_CENTER_DEG)

    # -- gestures -----------------------------------------------------------
    def nod(self, times: int = 1, delay: float = 0.25) -> None:
        for _ in range(times):
            self.set_tilt(self.tilt + 12)
            time.sleep(delay)
            self.set_tilt(self.tilt - 12)
            time.sleep(delay)
        self.set_tilt(config.TILT_CENTER_DEG)

    def shake(self, times: int = 1, delay: float = 0.2) -> None:
        for _ in range(times):
            self.set_pan(self.pan + 15)
            time.sleep(delay)
            self.set_pan(self.pan - 15)
            time.sleep(delay)
        self.set_pan(config.PAN_CENTER_DEG)

    def look_at(self, nx: float, ny: float) -> None:
        """Look toward a normalised offset (-1..1): face-follow target."""
        self.set_pan(nx * config.PAN_LIMIT_DEG)
        self.set_tilt(-ny * config.TILT_LIMIT_DEG + config.TILT_CENTER_DEG)

    def detach(self) -> None:
        self._pan_servo.detach()
        self._tilt_servo.detach()


def _test() -> None:
    """Bench-test: slow sweep on both servos. Run on the Pi with servos
    wired to the external 5 V rail (NOT the Pi's 5 V pin)."""
    head = Head(hardware=True)
    print("centering...")
    head.center()
    time.sleep(1)
    print("pan sweep -45 -> +45")
    for a in range(-45, 46, 15):
        head.set_pan(a)
        time.sleep(0.4)
    print("tilt sweep -20 -> +20")
    for a in range(-20, 21, 10):
        head.set_tilt(a)
        time.sleep(0.4)
    print("nod + shake")
    head.nod()
    head.shake()
    head.center()
    head.detach()
    print("servo test done — movement should have been smooth, no buzzing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pan-tilt head bench test")
    parser.add_argument("--test", action="store_true", help="sweep both servos")
    args = parser.parse_args()
    if args.test:
        _test()
    else:
        parser.print_help()
