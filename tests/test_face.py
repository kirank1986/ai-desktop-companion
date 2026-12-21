"""Tests for the OLED face renderer — no hardware needed.

Renders every expression to PNG (also serves as the preview set) and
checks the frames are the right size/mode and actually contain pixels.
Run:  python3 -m pytest tests/ -v   (or bash tests/run_tests.sh)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402
from PIL import Image  # noqa: E402

from pi.face import EXPRESSIONS, OledFace, render_frame  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "face-previews")


def _ink_pixels(img: Image.Image) -> int:
    return sum(1 for px in img.getdata() if px)


def test_all_expressions_render():
    for expr in EXPRESSIONS:
        img = render_frame(expr)
        assert img.size == (128, 64)
        assert img.mode == "1"
        assert _ink_pixels(img) > 50, f"{expr} rendered blank"


def test_blink_differs_from_open():
    open_img = render_frame("idle", blink=False)
    shut_img = render_frame("idle", blink=True)
    assert open_img.tobytes() != shut_img.tobytes()


def test_look_direction_moves_pupils():
    left = render_frame("following", look=(-1.0, 0.0))
    right = render_frame("following", look=(1.0, 0.0))
    assert left.tobytes() != right.tobytes()


def test_unknown_expression_rejected():
    with pytest.raises(ValueError):
        render_frame("angry")


def test_oloedface_headless_renders_and_saves(tmp_path):
    face = OledFace(hardware=False)
    assert face.hardware is False
    face.set_expression("happy")
    path = tmp_path / "happy.png"
    face.save(str(path))
    assert path.exists()
    assert Image.open(path).size == (128, 64)


def test_render_previews_to_docs():
    os.makedirs(OUT, exist_ok=True)
    for expr in EXPRESSIONS:
        img = render_frame(expr, look=(0.5, 0.0) if expr == "following" else (0.0, 0.0))
        img.resize((512, 256), Image.NEAREST).save(
            os.path.join(OUT, f"test-{expr}.png"))
    assert len(os.listdir(OUT)) >= len(EXPRESSIONS)
