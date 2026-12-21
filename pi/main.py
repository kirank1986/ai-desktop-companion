"""Main loop — wake -> listen -> think -> speak, with face + head.

States (shown on the OLED):
  idle       blinking eyes (face-follow tracking only with --camera)
  listening  listening eyes, head holds still (mic is live)
  thinking   thinking eyes while the LLM answers
  speaking   speaking mouth, gentle nod on long replies
  offline    shown when the LLM is unreachable and rules answered instead

Face-follow pauses during listening/speaking so STT/TTS get the CPU
(the Pi Zero 2 W can't do all three at once comfortably).

Run on the Pi:  ``python3 pi/main.py``
                (v1 default: lite mode — voice-only, NO camera.
                The camera is a later add-on; see README.)
                ``python3 pi/main.py --camera``  (enable face-follow
                once a camera is fitted — Pi Camera Module 3 or USB
                webcam; no rebuild needed)
                ``python3 pi/main.py --no-camera`` (same as default,
                explicit)
Host demo (no hardware — type instead of talking):
                ``python3 pi/main.py --text-demo``
"""

from __future__ import annotations

import argparse
import signal
import sys
import threading
import time

try:
    from . import config
    from .brain import Brain
    from .camera_follow import FaceFollower
    from .face import OledFace
    from .servos import Head
    from .speech import (WakeWordListener, listen_once, speak,
                         wait_for_button_or_key)
    from .preflight import run_preflight, print_report
except ImportError:  # run as a script: python3 pi/main.py
    import config  # type: ignore
    from brain import Brain  # type: ignore
    from camera_follow import FaceFollower  # type: ignore
    from face import OledFace  # type: ignore
    from servos import Head  # type: ignore
    from speech import (WakeWordListener, listen_once, speak,  # type: ignore
                        wait_for_button_or_key)
    from preflight import run_preflight, print_report  # type: ignore


class Companion:
    def __init__(self, lite: bool = False, no_camera: bool = False,
                 camera: bool = False):
        self.lite = lite or config.LITE_MODE
        # v1 default: NO camera — voice, face and servos only (lite
        # mode is on by default, and the camera is off by default).
        # Face-follow runs only when explicitly enabled: --camera on
        # the command line or COMPANION_CAMERA_ENABLED=1 in config.
        # --no-camera always wins over --camera.
        self.camera_enabled = (camera or config.CAMERA_ENABLED) \
            and not no_camera
        self.face_fps = config.FACE_FPS_LITE if self.lite else config.FACE_FPS
        self.brain = Brain()
        self.face = OledFace()
        self.head = Head()
        self.follower: FaceFollower | None = None
        self._stop = threading.Event()
        self._busy_talking = threading.Event()  # pauses face-follow
        self.state = "idle"
        self._follow_restarts = 0
        self._turn_failures = 0

    # -- face-follow thread -------------------------------------------------
    def _follow_loop(self) -> None:
        if not self.camera_enabled:
            return
        # Watchdog: if the follow thread dies (camera unplugged, OpenCV
        # crash), restart it up to 3 times, then stay in voice-only mode
        # instead of taking the whole robot down with it.
        while not self._stop.is_set() and self._follow_restarts <= 3:
            try:
                self.follower = FaceFollower(self.head, self.face)
                backend = self.follower.start()
                print(f"[follow] camera backend: {backend}")
            except Exception as e:
                print(f"[follow] disabled — camera failed: {e}")
                self.follower = None
                return
            try:
                while not self._stop.is_set():
                    if self._busy_talking.is_set():
                        time.sleep(0.2)
                        continue
                    try:
                        tracking = self.follower.step()
                    except Exception as e:
                        print(f"[follow] step failed: {e}")
                        raise
                    self.face.set_expression("following" if tracking else "idle")
                    time.sleep(1.0 / config.FOLLOW_FPS)
            except Exception as e:
                print(f"[follow] crashed ({e}); restarting…")
                self._follow_restarts += 1
                try:
                    self.follower.stop()
                except Exception:
                    pass
                self.follower = None
                time.sleep(1.0)
                continue
            break
        if self._follow_restarts > 3:
            print("[follow] gave up after 3 restarts — voice-only mode.")
        try:
            if self.follower is not None:
                self.follower.stop()
        except Exception:
            pass

    # -- face animation thread ----------------------------------------------
    def _face_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.face.tick()
            except Exception as e:
                # A dead OLED must not kill the voice loop: log once and
                # keep going headless (the face just stops updating).
                print(f"[face] tick failed ({e}); continuing headless.")
                time.sleep(1.0)
                continue
            time.sleep(1.0 / self.face_fps)

    def _set_state(self, state: str) -> None:
        self.state = state
        if state in ("idle", "listening", "thinking", "speaking", "offline"):
            # "following" is set by the follow loop, not here.
            if state != "idle":
                self.face.set_expression(state)

    # -- one conversation turn ----------------------------------------------
    def handle_turn(self, user_text: str) -> str:
        """STT text in -> spoken reply out. Returns the reply text."""
        self._busy_talking.set()
        try:
            self._set_state("thinking")
            reply = self.brain.reply(user_text)
            if self.brain.last_backend == "rules":
                self.face.set_expression("offline")
            else:
                self._set_state("speaking")
            print(f"[brain:{self.brain.last_backend}] {reply}")
            try:
                speak(reply)
            except RuntimeError as e:
                print(f"[tts] could not speak ({e}); reply printed above.")
                self._turn_failures += 1
            if len(reply) > 120:
                try:
                    self.head.nod(times=1)
                except Exception as e:
                    print(f"[servos] nod failed ({e}); ignoring.")
            self._turn_failures = 0
            return reply
        finally:
            self._busy_talking.clear()
            self._set_state("idle")

    # -- main loop ------------------------------------------------------------
    def run(self) -> None:
        # Fail fast, with a clear message, instead of crashing halfway
        # through the first conversation (missing model, no I2C, …).
        report = run_preflight()
        print_report(report)
        if not report["can_run"]:
            print("Chitty cannot start — fix the FATAL item(s) above.")
            return
        if report["degraded"]:
            print("Running degraded — see above. Voice still works; "
                  "missing modules are skipped, not fatal.")
        if self.camera_enabled:
            print("[mode] CAMERA — face-follow on, "
                  f"face at {self.face_fps} fps. "
                  "Head tracks the largest face it sees.")
        elif self.lite:
            print("[mode] LITE (v1 default) — voice-only, no camera, "
                  f"face at {self.face_fps} fps. Smoothest on the Zero 2 W. "
                  "Add a camera later with --camera (see README).")
        print("Chitty is awake. Say 'hey chitty' or press the button.")
        print(f"Brain mode: {config.LLM_MODE} "
              f"(model {config.LLM_MODEL}, backend: {self.brain.last_backend})")
        signal.signal(signal.SIGTERM, lambda *_: self._stop.set())
        threading.Thread(target=self._face_loop, daemon=True).start()
        threading.Thread(target=self._follow_loop, daemon=True).start()
        try:
            wake = WakeWordListener()
        except Exception as e:
            print(f"[wake] listener unavailable ({e}) — button only.")
            wake = None
        try:
            while not self._stop.is_set():
                try:
                    heard = wake.wait() if wake is not None else False
                except RuntimeError as e:
                    print(f"[wake] {e} — press the button instead.")
                    heard = wait_for_button_or_key()
                except Exception as e:
                    print(f"[wake] unexpected error ({e}); button instead.")
                    heard = wait_for_button_or_key()
                if not heard:
                    continue
                self._set_state("listening")
                try:
                    self.head.center()
                except Exception as e:
                    print(f"[servos] center failed ({e}); ignoring.")
                try:
                    text = listen_once()
                except RuntimeError as e:
                    print(f"[stt] {e}")
                    self._set_state("idle")
                    self._turn_failures += 1
                    if self._turn_failures >= 5:
                        print("[stt] 5 turns failed in a row — check the "
                              "mic (python3 checks/check_mic.py). Stopping.")
                        break
                    continue
                if not text:
                    print("[stt] heard nothing.")
                    self._set_state("idle")
                    continue
                print(f"[you] {text}")
                self.handle_turn(text)
        except KeyboardInterrupt:
            print("\nGoodbye — going to sleep.")
        finally:
            self._stop.set()
            time.sleep(0.2)  # let the threads notice the stop flag
            try:
                self.face.set_expression("sleeping")
                self.face.tick()
            except Exception:
                pass
            try:
                self.head.center()
                self.head.detach()
            except Exception:
                pass


def text_demo() -> None:
    """Host demo: type instead of talking; face frames saved as PNGs.

    Proves the brain + face wiring without any hardware.
    """
    import os
    brain = Brain()
    face = OledFace(hardware=False)
    out = os.path.join(os.path.dirname(__file__), "..", "docs", "demo-turns")
    os.makedirs(out, exist_ok=True)
    print("Text demo — type a message (empty line quits).")
    print(f"Brain mode: {config.LLM_MODE}; no API key -> rules fallback.")
    n = 0
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            break
        face.set_expression("thinking")
        reply = brain.reply(text)
        face.set_expression("offline" if brain.last_backend == "rules"
                            else "speaking")
        n += 1
        face.save(os.path.join(out, f"turn{n:02d}-{brain.last_backend}.png"))
        print(f"chitty [{brain.last_backend}]> {reply}")
    print(f"Saved {n} face frame(s) to {out}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Desktop companion robot")
    parser.add_argument("--text-demo", action="store_true",
                        help="host demo: typed chat, PNG face frames")
    parser.add_argument("--lite", "--low-power", dest="lite",
                        action="store_true",
                        help="slower face animation — on by default in v1 "
                             "(see config.LITE_MODE); keeps the voice path "
                             "smoothest on the Pi Zero 2 W")
    parser.add_argument("--camera", action="store_true",
                        help="enable camera face-follow (Pi Camera Module 3 "
                             "or USB webcam must be fitted; off by default "
                             "in v1 — see README 'Adding the camera later')")
    parser.add_argument("--no-camera", action="store_true",
                        help="disable camera face-follow (voice + face only) "
                             "— the v1 default, explicit")
    parser.add_argument("--preflight", action="store_true",
                        help="run the startup checks and exit")
    args = parser.parse_args(argv)
    if args.preflight:
        report = run_preflight()
        print_report(report)
        return 0 if report["can_run"] else 1
    if args.text_demo:
        text_demo()
        return 0
    Companion(lite=args.lite, no_camera=args.no_camera,
              camera=args.camera).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
