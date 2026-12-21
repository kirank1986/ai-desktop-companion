"""Check the camera: Pi Camera Module 3 (CSI/Picamera2) or USB webcam.

Real hardware: opens the camera (``config.CAMERA_SOURCE``, auto =
Picamera2 first, USB fallback), captures N frames, measures fps, saves
one frame, and runs the Haar face detector. Finding no face is NOT a
failure — it just means nobody is in front of the camera; the check
reports it and still passes if frames were captured.
Mock mode: a synthetic 320x240 frame + a fake cascade returning a face
rect exercises the capture/detect/track math with no camera.

Usage:
    python3 checks/check_camera.py [--mock] [--frames N]
Exit: 0 = PASS, 1 = FAIL.

When the camera is disabled in config (the v1 default — no camera
fitted, ``COMPANION_CAMERA_ENABLED`` unset), the check SKIPs instead
of failing: there is nothing to test, and a missing camera is not a
defect in the lite build. ``check_all.py`` reports it as SKIP.
To exercise the camera logic without hardware, enable it first:
``COMPANION_CAMERA_ENABLED=1 python3 checks/check_camera.py --mock``.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import Check, output_dir, parse_args  # noqa: E402

try:
    from pi import config  # noqa: E402
    from pi.camera_follow import Camera, FaceDetector, FollowController  # noqa: E402
except ImportError as e:  # pragma: no cover
    print(f"FAIL: check_camera — cannot import pi.camera_follow: {e}")
    raise SystemExit(1)


class _FakeCascade:
    """Stand-in cascade that always 'finds' one face, right of centre."""

    def detectMultiScale(self, gray, **kwargs):
        return [(190, 90, 60, 60)]  # (x, y, w, h)


def _synthetic_frame():
    """A plain 320x240 BGR frame (numpy) for mock mode."""
    import numpy as np
    frame = np.zeros((config.FRAME_HEIGHT, config.FRAME_WIDTH, 3),
                     dtype="uint8")
    frame[80:160, 180:250] = 200  # bright block where the 'face' is
    return frame


def main() -> int:
    def extra(p):
        p.add_argument("--frames", type=int, default=5,
                       help="frames to capture (default 5)")
    args = parse_args("Check the camera and face detection", extra)
    chk = Check("camera", args.mock)

    # v1 lite build: no camera fitted and none configured — skip, don't
    # fail. The "STATUS: SKIP" line is how check_all.py knows this
    # module was skipped rather than passed.
    if not config.CAMERA_ENABLED:
        chk.skip("camera disabled in config — v1 lite build has no camera",
                 "fit a Pi Camera Module 3 + Zero CSI cable (or USB webcam) "
                 "and set COMPANION_CAMERA_ENABLED=1, or run Chitty with "
                 "--camera; see README 'Adding the camera later'")
        print("STATUS: SKIP")
        return chk.finish()

    if args.mock:
        frame = _synthetic_frame()
        detector = FaceDetector(cascade=_FakeCascade())
        rect = detector.detect(frame)
        chk.sub("synthetic frame is 320x240", frame.shape == (240, 320, 3),
                f"shape={frame.shape}")
        chk.sub("face detector finds the synthetic face", rect is not None,
                f"rect={rect}")
        ctrl = FollowController()
        move = ctrl.update(rect) if rect else None
        chk.sub("follow controller moves the head toward the face",
                move is not None and move[0] > 0,
                f"move={move} (d_pan should be +ve: face is right of centre)")
        path = os.path.join(output_dir(), "camera_test.png")
        try:
            from PIL import Image
            Image.fromarray(frame[:, :, ::-1]).save(path)
            chk.sub("frame saved", os.path.getsize(path) > 0, path)
        except Exception as e:  # noqa: BLE001
            chk.sub("frame saved", False, str(e))
        return chk.finish()

    # --- real hardware -----------------------------------------------------
    try:
        cam = Camera()
    except Exception as e:  # noqa: BLE001
        chk.sub("camera object created", False, str(e))
        return chk.finish()

    try:
        backend = cam.open()
    except Exception as e:  # noqa: BLE001
        chk.sub("camera opens", False,
                f"{e} — fix: CSI ribbon seated + camera_auto_detect=1 in "
                "config.txt (Pi Camera), or /dev/video0 present (USB webcam); "
                "try: libcamera-hello --timeout 2000")
        return chk.finish()
    chk.sub(f"camera opens (backend: {backend})", True)

    frames = 0
    t0 = time.monotonic()
    last = None
    for _ in range(args.frames):
        frame = cam.read()
        if frame is None:
            break
        frames += 1
        last = frame
    elapsed = time.monotonic() - t0
    fps = frames / elapsed if elapsed > 0 else 0.0
    chk.sub(f"captured {frames}/{args.frames} frames",
            frames == args.frames, f"{fps:.1f} fps (expect ~5 fps on Zero 2 W)")
    if last is not None:
        path = os.path.join(output_dir(), "camera_frame.jpg")
        try:
            import cv2
            cv2.imwrite(path, last)
            chk.sub("frame saved", os.path.getsize(path) > 0, path)
        except Exception as e:  # noqa: BLE001
            chk.sub("frame saved", False, str(e))
        try:
            detector = FaceDetector()
            rect = detector.detect(last)
            if rect is None:
                chk.warn("no face detected in the captured frame",
                         "stand in front of the camera and re-run — "
                         "this is not a failure by itself")
            else:
                chk.sub("face detected in captured frame", True, f"rect={rect}")
        except Exception as e:  # noqa: BLE001
            chk.sub("face detector runs", False, str(e))
    cam.close()
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
