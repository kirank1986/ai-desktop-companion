"""Main loop — wake -> listen -> think -> speak, with face + head.

States (shown on the OLED):
  idle       blinking eyes, face-follow tracking when a face is visible
  listening  listening eyes, head holds still (mic is live)
  thinking   thinking eyes while the LLM answers
  speaking   speaking mouth, gentle nod on long replies
  offline    shown when the LLM is unreachable and rules answered instead

Face-follow pauses during listening/speaking so STT/TTS get the CPU
(the Pi Zero 2 W can't do all three at once comfortably).

Run on the Pi:  ``python3 pi/main.py``
Host demo (no hardware — type instead of talking):
                ``python3 pi/main.py --text-demo``
"""

from __future__ import annotations

import argparse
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
except ImportError:  # run as a script: python3 pi/main.py
    import config  # type: ignore
    from brain import Brain  # type: ignore
    from camera_follow import FaceFollower  # type: ignore
    from face import OledFace  # type: ignore
    from servos import Head  # type: ignore
    from speech import (WakeWordListener, listen_once, speak,  # type: ignore
                        wait_for_button_or_key)


class Companion:
    def __init__(self):
        self.brain = Brain()
        self.face = OledFace()
        self.head = Head()
        self.follower: FaceFollower | None = None
        self._stop = threading.Event()
        self._busy_talking = threading.Event()  # pauses face-follow
        self.state = "idle"

    # -- face-follow thread -------------------------------------------------
    def _follow_loop(self) -> None:
        if not config.CAMERA_ENABLED:
            return
        try:
            self.follower = FaceFollower(self.head, self.face)
            backend = self.follower.start()
            print(f"[follow] camera backend: {backend}")
        except Exception as e:
            print(f"[follow] disabled — camera failed: {e}")
            self.follower = None
            return
        while not self._stop.is_set():
            if self._busy_talking.is_set():
                time.sleep(0.2)
                continue
            try:
                tracking = self.follower.step()
            except Exception as e:
                print(f"[follow] step failed: {e}")
                time.sleep(0.5)
                continue
            self.face.set_expression("following" if tracking else "idle")
            time.sleep(1.0 / config.FOLLOW_FPS)
        self.follower.stop()

    # -- face animation thread ----------------------------------------------
    def _face_loop(self) -> None:
        while not self._stop.is_set():
            self.face.tick()
            time.sleep(1.0 / config.FACE_FPS)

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
            if len(reply) > 120:
                self.head.nod(times=1)
            return reply
        finally:
            self._busy_talking.clear()
            self._set_state("idle")

    # -- main loop ------------------------------------------------------------
    def run(self) -> None:
        print("Chitty is awake. Say 'hey chitty' or press the button.")
        print(f"Brain mode: {config.LLM_MODE} "
              f"(model {config.LLM_MODEL}, backend: {self.brain.last_backend})")
        threading.Thread(target=self._face_loop, daemon=True).start()
        threading.Thread(target=self._follow_loop, daemon=True).start()
        wake = WakeWordListener()
        try:
            while True:
                try:
                    heard = wake.wait()
                except RuntimeError as e:
                    print(f"[wake] {e} — press the button instead.")
                    heard = wait_for_button_or_key()
                if not heard:
                    continue
                self._set_state("listening")
                self.head.center()
                try:
                    text = listen_once()
                except RuntimeError as e:
                    print(f"[stt] {e}")
                    self._set_state("idle")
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
            self.face.set_expression("sleeping")
            self.face.tick()
            self.head.center()
            self.head.detach()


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
    args = parser.parse_args(argv)
    if args.text_demo:
        text_demo()
        return 0
    Companion().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
