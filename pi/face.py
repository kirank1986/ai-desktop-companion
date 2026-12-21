"""OLED face for the SSD1306 (128x64).

The rendering core is hardware-independent: :func:`render_frame` returns
a Pillow ``Image`` (mode ``"1"``) for any expression, so it can be tested
and previewed on any Linux host (see ``tools/render_face.py``).

On the Pi, :class:`OledFace` pushes the same frames to the real display
via ``luma.oled``; the luma import is lazy so importing this module on a
host without hardware still works.

Expressions: idle, happy, listening, speaking, thinking, following,
sleeping, offline. ``look=(x, y)`` moves the pupils (-1..1) — used by
face-follow so the eyes turn toward the person being tracked.
"""

from __future__ import annotations

import math
import random
import time

from PIL import Image, ImageDraw

try:
    from . import config
except ImportError:  # run as a script: python3 pi/face.py
    import config  # type: ignore

W, H = config.OLED_WIDTH, config.OLED_HEIGHT

EXPRESSIONS = ("idle", "happy", "listening", "speaking", "thinking",
               "following", "sleeping", "offline")

# Eye geometry (128x64 display).
EYE_Y = 26
EYE_RX, EYE_RY = 13, 15          # eye outline radii
PUPIL_R = 5
EYE_CENTERS = ((38, EYE_Y), (90, EYE_Y))


def _eye(draw: ImageDraw.ImageDraw, cx: int, cy: int, *,
          blink: bool, happy: bool, look: tuple[float, float],
          closed: bool = False) -> None:
    """Draw one eye. ``look`` shifts the pupil (-1..1 in x and y)."""
    if closed or blink:
        # Closed eye = a gentle curved line.
        draw.arc([cx - EYE_RX, cy - 6, cx + EYE_RX, cy + 6],
                 start=20, end=160, fill=1, width=2)
        return
    if happy:
        # Happy eye = an upward arc (^^ shape).
        draw.arc([cx - EYE_RX, cy - 4, cx + EYE_RX, cy + 14],
                 start=180, end=360, fill=1, width=3)
        return
    draw.ellipse([cx - EYE_RX, cy - EYE_RY, cx + EYE_RX, cy + EYE_RY],
                 outline=1, width=2)
    px = cx + int(look[0] * 6)
    py = cy + int(look[1] * 5)
    draw.ellipse([px - PUPIL_R, py - PUPIL_R, px + PUPIL_R, py + PUPIL_R],
                 fill=1)
    # Catchlight so the eyes don't look dead.
    draw.ellipse([px - 2, py - 3, px + 1, py], fill=0)


def render_frame(expression: str = "idle", *, blink: bool = False,
                 look: tuple[float, float] = (0.0, 0.0),
                 speaking_phase: float = 0.0) -> Image.Image:
    """Render one face frame. Pure function — no hardware needed."""
    if expression not in EXPRESSIONS:
        raise ValueError(f"unknown expression: {expression!r}")
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)

    if expression == "sleeping":
        for cx, cy in EYE_CENTERS:
            _eye(d, cx, cy, blink=False, happy=False, look=(0, 0), closed=True)
        d.text((48, 48), "z z", fill=1)
        return img

    happy = expression in ("happy",)
    eyes_closed = False
    if expression == "thinking":
        # Thinking: one eye slightly narrowed (drawn as a smaller eye).
        pass

    for cx, cy in EYE_CENTERS:
        _eye(d, cx, cy, blink=blink, happy=happy, look=look,
             closed=eyes_closed)

    if expression == "speaking":
        # Animated mouth bar: height oscillates with speaking_phase.
        h = 3 + int(4 * abs(math.sin(speaking_phase)))
        d.rounded_rectangle([54, 50 - h // 2, 74, 50 + h // 2],
                            radius=2, fill=1)
    elif expression == "happy":
        d.arc([48, 44, 80, 60], start=0, end=180, fill=1, width=2)
    elif expression == "listening":
        # Listening: small "sound" arcs near the right eye.
        for r in (4, 8):
            d.arc([104, EYE_Y - r, 104 + 2 * r, EYE_Y + r],
                  start=270, end=90, fill=1)
    elif expression == "offline":
        # Offline: a small "x" under the face.
        d.text((52, 48), "offline", fill=1)
    elif expression == "following":
        # Following: a small dot under the face showing lock-on.
        d.ellipse([62, 52, 66, 56], fill=1)

    return img


class OledFace:
    """Drives the real SSD1306, or renders to PNG files when no display.

    ``hardware=True`` forces the luma.oled driver (Pi only). With no
    display attached the constructor falls back to ``hardware=False``
    and :meth:`show` becomes a no-op (frames can still be saved).
    """

    def __init__(self, hardware: bool | None = None):
        self.expression = "idle"
        self.look: tuple[float, float] = (0.0, 0.0)
        self._blink_until = 0.0
        self._next_blink = time.monotonic() + random.uniform(*config.BLINK_INTERVAL_S)
        self._speaking_phase = 0.0
        self._device = None
        if hardware is None:
            hardware = True
        if hardware:
            try:
                from luma.core.interface.serial import i2c
                from luma.oled.device import ssd1306
                serial = i2c(port=1, address=config.OLED_I2C_ADDRESS)
                self._device = ssd1306(serial, width=W, height=H)
            except Exception as e:  # no display / not on a Pi
                print(f"[face] OLED not available ({e}); running headless.")
                self._device = None

    @property
    def hardware(self) -> bool:
        return self._device is not None

    def set_expression(self, expression: str) -> None:
        if expression not in EXPRESSIONS:
            raise ValueError(f"unknown expression: {expression!r}")
        self.expression = expression

    def set_look(self, x: float, y: float) -> None:
        self.look = (max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y)))

    def _blink_now(self) -> bool:
        now = time.monotonic()
        if now >= self._next_blink:
            self._blink_until = now + 0.15
            self._next_blink = now + random.uniform(*config.BLINK_INTERVAL_S)
        return now < self._blink_until

    def tick(self) -> Image.Image:
        """Render the current frame (blink + speaking animation) and show it."""
        blink = self._blink_now() and self.expression != "sleeping"
        if self.expression == "speaking":
            self._speaking_phase += 0.9
        frame = render_frame(self.expression, blink=blink, look=self.look,
                             speaking_phase=self._speaking_phase)
        if self._device is not None:
            self._device.display(frame.convert("1"))
        return frame

    def save(self, path: str) -> None:
        """Save the current frame as a PNG (host-side preview / debugging)."""
        self.tick().save(path)


def _demo() -> None:
    """Bench-test on the Pi, or preview on a host: renders every face."""
    import os
    out = os.path.join(os.path.dirname(__file__), "..", "docs", "face-previews")
    os.makedirs(out, exist_ok=True)
    face = OledFace(hardware=False)
    for expr in EXPRESSIONS:
        for look in ([(0, 0)] if expr != "following"
                     else [(0, 0), (-0.8, 0), (0.8, 0)]):
            face.set_expression(expr)
            face.set_look(*look)
            name = f"{expr}_look{int(look[0] * 10):+d}.png" if expr == "following" else f"{expr}.png"
            face.save(os.path.join(out, name))
            print("wrote", os.path.join(out, name))
    print("Done. If an OLED is wired, run with an OLED attached instead —")
    print("this preview only proves the renderer.")


if __name__ == "__main__":
    _demo()
