"""Face-follow — optional camera add-on (not part of the v1 build).

The v1 robot starts WITHOUT a camera. When one is fitted later
(Pi Camera Module 3 + Pi Zero CSI cable, or any UVC USB webcam),
run with ``python3 pi/main.py --camera`` and this module takes over
the head. No rebuild needed — the code and the housing already
support it (see README "Adding the camera later").

Pipeline:
  camera frame (320x240) -> Haar face detection -> largest face
  -> :class:`FollowController` -> pan/tilt deltas for the head
  -> OLED "following" eyes (pupils turn toward the person)

Camera sources, tried in order for ``CAMERA_SOURCE="auto"``:
  1. Pi Camera Module 3 via Picamera2 (CSI ribbon) — preferred.
  2. Any UVC USB webcam via OpenCV ``VideoCapture`` — fallback.

The tracking *math* (:class:`FollowController`) is pure Python with no
hardware or OpenCV dependency, so it is fully testable on any host —
see ``tests/test_camera_follow.py``.

Honest limits (also in the README): ~5 fps at 320x240 on the Pi Zero
2 W; the loop pauses while listening/speaking so STT/TTS get the CPU;
Haar cascades find frontal faces well and struggle with profiles and
low light; the largest face wins, so in a group it tracks the closest
person.
"""

from __future__ import annotations

import argparse
import time

try:
    from . import config
except ImportError:  # run as a script
    import config  # type: ignore


# ---------------------------------------------------------------------------
# Tracking math — pure, hardware-free, unit-tested.
# ---------------------------------------------------------------------------

class FollowController:
    """Turns a face rectangle into smooth pan/tilt head movements.

    ``update`` returns ``(d_pan, d_tilt, look_x, look_y)``:
    * ``d_pan`` / ``d_tilt`` — degrees to move the head this frame
      (already dead-zoned, smoothed and clamped).
    * ``look_x`` / ``look_y`` — -1..1 pupil offsets for the OLED face,
      so the eyes turn toward the person even before the head arrives.
    Returns ``None`` when no face is visible (caller holds position).
    """

    def __init__(self, frame_width: int | None = None,
                 frame_height: int | None = None,
                 smoothing: float | None = None,
                 dead_zone_px: float | None = None):
        self.frame_w = frame_width or config.FRAME_WIDTH
        self.frame_h = frame_height or config.FRAME_HEIGHT
        self.smoothing = smoothing if smoothing is not None else config.FOLLOW_SMOOTHING
        self.dead_zone = dead_zone_px if dead_zone_px is not None else config.FOLLOW_DEAD_ZONE_PX
        # Degrees of head movement per pixel of face offset. A face at the
        # frame edge should demand roughly the full pan range.
        self.pan_per_px = config.PAN_LIMIT_DEG / (self.frame_w / 2)
        self.tilt_per_px = config.TILT_LIMIT_DEG / (self.frame_h / 2)

    def update(self, face_rect: tuple[int, int, int, int] | None):
        """``face_rect`` is (x, y, w, h) in frame pixels, or None."""
        if face_rect is None:
            return None
        x, y, w, h = face_rect
        cx, cy = x + w / 2, y + h / 2
        dx = cx - self.frame_w / 2   # +ve: face is right of centre
        dy = cy - self.frame_h / 2   # +ve: face is below centre
        if abs(dx) < self.dead_zone:
            dx = 0
        if abs(dy) < self.dead_zone:
            dy = 0
        # Head pans toward the face; tilts up when the face is high
        # (face above centre -> dy negative -> tilt positive = look up).
        d_pan = dx * self.pan_per_px * self.smoothing
        d_tilt = -dy * self.tilt_per_px * self.smoothing
        look_x = max(-1.0, min(1.0, dx / (self.frame_w / 2)))
        look_y = max(-1.0, min(1.0, dy / (self.frame_h / 2)))
        return d_pan, d_tilt, look_x, look_y


# ---------------------------------------------------------------------------
# Face detection (OpenCV Haar cascade — ships with opencv-python)
# ---------------------------------------------------------------------------

class FaceDetector:
    """Largest frontal face in a frame, or None. Lazy cv2 import."""

    def __init__(self, cascade=None):
        # Injected cascade = test seam: its canned rects are already in
        # full-frame coordinates, so downscaling must be skipped for it.
        self._injected = cascade is not None
        if cascade is not None:
            self._cascade = cascade  # test seam: fake cascade
            return
        try:
            import cv2
        except ImportError as e:
            raise RuntimeError(
                "Face detection needs OpenCV ('python3-opencv' via apt "
                "or 'opencv-python-headless' via pip)."
            ) from e
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._cascade = cv2.CascadeClassifier(path)
        if self._cascade.empty():
            raise RuntimeError(f"Haar cascade not found at {path}.")

    def detect(self, frame) -> tuple[int, int, int, int] | None:
        """``frame`` is a BGR numpy array. Returns largest (x, y, w, h).

        Detection runs on a downscaled copy (``FOLLOW_DETECT_WIDTH``,
        default 160 px wide) — Haar cost grows with pixels, so this is
        ~4x cheaper than 320x240, and the rect is scaled back up.
        """
        try:
            import cv2
            h, w = frame.shape[:2]
            if self._injected:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                scale = 1.0
            else:
                scale = config.FOLLOW_DETECT_WIDTH / max(w, 1)
                small = cv2.resize(frame, (config.FOLLOW_DETECT_WIDTH,
                                            max(1, int(h * scale))))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        except ImportError:
            # Host without OpenCV (tests use a fake cascade): plain
            # numpy grayscale is enough for the cascade stand-in.
            import numpy as np
            gray = np.mean(frame, axis=2).astype("uint8")
            scale = 1.0
        faces = self._cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(20, 20))
        if len(faces) == 0:
            return None
        x, y, fw, fh = max((tuple(map(int, f)) for f in faces),
                           key=lambda f: f[2] * f[3])
        if scale != 1.0:
            inv = 1.0 / scale
            return (int(x * inv), int(y * inv), int(fw * inv), int(fh * inv))
        return (x, y, fw, fh)


# ---------------------------------------------------------------------------
# Camera capture — Picamera2 preferred, USB webcam fallback
# ---------------------------------------------------------------------------

class Camera:
    """Frame source. ``source``: "auto" | "picamera" | "usb".

    ``read()`` returns a BGR numpy array at ``config`` resolution, or
    None when a frame could not be captured. Use as a context manager.
    """

    def __init__(self, source: str | None = None):
        self.source = source or config.CAMERA_SOURCE
        self.backend: str | None = None
        self._picam = None
        self._cap = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *exc):
        self.close()

    def open(self) -> str:
        """Open the camera; returns the backend actually used."""
        attempts = []
        if self.source in ("auto", "picamera"):
            attempts.append("picamera")
        if self.source in ("auto", "usb"):
            attempts.append("usb")
        errors = []
        for backend in attempts:
            try:
                if backend == "picamera":
                    self._open_picamera()
                else:
                    self._open_usb()
            except Exception as e:
                errors.append(f"{backend}: {e}")
                continue
            self.backend = backend
            return backend
        raise RuntimeError("No camera available. Tried: " + "; ".join(errors))

    def _open_picamera(self) -> None:
        from picamera2 import Picamera2
        self._picam = Picamera2()
        cfg = self._picam.create_preview_configuration(
            main={"size": (config.FRAME_WIDTH, config.FRAME_HEIGHT),
                  "format": "RGB888"})
        self._picam.configure(cfg)
        self._picam.start()
        time.sleep(0.5)  # sensor warm-up

    def _open_usb(self) -> None:
        import cv2
        self._cap = cv2.VideoCapture(config.CAMERA_INDEX)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        if not self._cap.isOpened():
            raise RuntimeError(f"USB camera /dev/video{config.CAMERA_INDEX} "
                               "did not open.")

    def read(self):
        """One BGR frame, or None."""
        if self.backend == "picamera":
            import cv2
            rgb = self._picam.capture_array()
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        if self.backend == "usb":
            ok, frame = self._cap.read()
            return frame if ok else None
        return None

    def close(self) -> None:
        if self._picam is not None:
            self._picam.stop()
            self._picam = None
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self.backend = None


# ---------------------------------------------------------------------------
# Follow loop — one step per call so main.py can interleave it with the
# face thread and pause it during speech.
# ---------------------------------------------------------------------------

class FaceFollower:
    """Owns camera + detector + controller; call :meth:`step` per frame."""

    def __init__(self, head, face, camera: Camera | None = None,
                 detector: FaceDetector | None = None):
        self.head = head
        self.face = face
        self.camera = camera or Camera()
        self.detector = detector or FaceDetector()
        self.controller = FollowController()
        self.tracking = False  # True while a face is currently locked
        self.backend: str | None = None
        # Frame-skipping: detection runs every FOLLOW_DETECT_EVERY frames;
        # in between, the last face rect is reused so the head keeps
        # moving smoothly without paying Haar cost on every frame.
        self._frame_no = 0
        self._last_rect: tuple[int, int, int, int] | None = None
        self._last_seen_frame = -10 ** 9

    def start(self) -> str:
        self.backend = self.camera.open()
        return self.backend

    def step(self) -> bool:
        """Capture, detect (every Nth frame), move head + eyes.

        Returns True if tracking. Between detection frames the last
        rect is reused for up to FOLLOW_DETECT_EVERY frames; after that
        with no new detection the head holds (no wandering).
        """
        frame = self.camera.read()
        if frame is None:
            self.tracking = False
            return False
        self._frame_no += 1
        if self._frame_no % config.FOLLOW_DETECT_EVERY == 1:
            rect = self.detector.detect(frame)
            if rect is not None:
                self._last_rect = rect
                self._last_seen_frame = self._frame_no
            elif self._frame_no - self._last_seen_frame > config.FOLLOW_DETECT_EVERY:
                self._last_rect = None
        move = self.controller.update(self._last_rect)
        if move is None:
            self.tracking = False
            return False
        d_pan, d_tilt, look_x, look_y = move
        self.head.move_by(d_pan, d_tilt)
        self.face.set_look(look_x, look_y)
        self.tracking = True
        return True

    def stop(self) -> None:
        self.camera.close()
        self.tracking = False


def _test() -> None:
    """Live check on the Pi: print tracking state, move the head."""
    try:
        from .servos import Head
        from .face import OledFace
    except ImportError:  # run as a script: python3 pi/camera_follow.py
        from servos import Head  # type: ignore
        from face import OledFace  # type: ignore
    head = Head(hardware=True)
    face = OledFace()
    face.set_expression("following")
    follower = FaceFollower(head, face)
    print("camera backend:", follower.start())
    print("Move your face side to side. Ctrl-C to stop.")
    try:
        while True:
            tracking = follower.step()
            print(f"\rtracking={tracking} pan={head.pan:+.1f} "
                  f"tilt={head.tilt:+.1f}", end="", flush=True)
            time.sleep(1.0 / config.FOLLOW_FPS)
    except KeyboardInterrupt:
        print("\nstopping.")
    finally:
        follower.stop()
        head.center()
        head.detach()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Face-follow live test")
    parser.add_argument("--test", action="store_true",
                        help="run the live tracking loop")
    args = parser.parse_args()
    if args.test:
        _test()
    else:
        parser.print_help()
