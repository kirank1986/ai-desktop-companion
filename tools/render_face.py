#!/usr/bin/env python3
"""Render every OLED face expression to PNG files — no hardware needed.

Usage:
    python3 tools/render_face.py [--out DIR] [--scale N]

Previews land in docs/face-previews/ by default, scaled 4x so the
128x64 faces are actually visible in a file browser.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pi.face import EXPRESSIONS, render_frame  # noqa: E402
from PIL import Image  # noqa: E402

LOOKS = {
    "following": [(0.0, 0.0), (-0.8, 0.0), (0.8, 0.0), (0.0, -0.6)],
}


def main() -> None:
    p = argparse.ArgumentParser(description="Render OLED face previews")
    p.add_argument("--out", default=os.path.join(
        os.path.dirname(__file__), "..", "docs", "face-previews"))
    p.add_argument("--scale", type=int, default=4)
    args = p.parse_args()
    os.makedirs(args.out, exist_ok=True)
    made = []
    for expr in EXPRESSIONS:
        looks = LOOKS.get(expr, [(0.0, 0.0)])
        for look in looks:
            for blink in ((True, False) if expr == "idle" else (False,)):
                img = render_frame(expr, blink=blink, look=look,
                                   speaking_phase=1.2)
                if args.scale != 1:
                    img = img.resize((img.width * args.scale,
                                      img.height * args.scale),
                                     Image.NEAREST)
                name = f"{expr}_look{int(look[0] * 10):+d}_{int(look[1] * 10):+d}"
                if blink:
                    name += "_blink"
                path = os.path.join(args.out, name + ".png")
                img.save(path)
                made.append(path)
    for path in made:
        print("wrote", path)
    print(f"{len(made)} preview(s) in {args.out}")


if __name__ == "__main__":
    main()
