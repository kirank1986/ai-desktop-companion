"""Voice: wake-word -> offline STT -> (LLM brain) -> offline TTS.

Pipeline (all imports lazy/guarded — importing this module on a host
without a mic or models still works; the functions raise a clear
``RuntimeError`` only when actually called without their backend):

* Wake-word: Vosk keyword spotting on the live mic stream, listening
  for ``config.WAKE_WORD`` ("hey chitty"). Lightweight enough for the
  Pi Zero 2 W, but less robust than Porcupine/openWakeWord in noise —
  see README limitations. Push-to-talk (GPIO button, or Enter on a
  host) is the reliable path and always works.
* STT: Vosk small model (default, fast) or Whisper tiny (slower, more
  accurate). Runs fully offline; no audio leaves the Pi.
* TTS: Piper (natural, offline) with ``espeak`` as fallback.

The mic is opened once per utterance and closed afterwards, so the
wake-word listener and the STT step never fight over the device.
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading

try:
    from . import config
except ImportError:  # run as a script
    import config  # type: ignore

SAMPLE_RATE = 16000

# Cached Vosk model (module-level singleton). Loading the small model
# costs ~50 MB RAM and ~1-2 s on the Zero 2 W; the old code created a
# fresh Model on EVERY wake-word wait and EVERY utterance, which wasted
# both. Load once, reuse for wake-word + STT for the whole run.
_vosk_model = None


def _get_vosk_model():
    """Load the Vosk model once and cache it. Raises RuntimeError if missing."""
    global _vosk_model
    if _vosk_model is not None:
        return _vosk_model
    from vosk import Model
    if not os.path.isdir(config.VOSK_MODEL_DIR):
        raise RuntimeError(
            f"Vosk model not found at {config.VOSK_MODEL_DIR}. "
            "Download it per tools/install.sh."
        )
    _vosk_model = Model(config.VOSK_MODEL_DIR)
    return _vosk_model


# ---------------------------------------------------------------------------
# Wake-word (Vosk keyword spotting)
# ---------------------------------------------------------------------------

class WakeWordListener:
    """Listens for ``config.WAKE_WORD`` on the mic. Blocks in :meth:`wait`.

    On a host without Vosk/a mic, :meth:`wait` raises RuntimeError with a
    plain message. Use :func:`wait_for_button_or_key` instead.
    """

    def __init__(self, wake_word: str | None = None):
        self.wake_word = (wake_word or config.WAKE_WORD).lower()

    def wait(self, timeout_s: float | None = None) -> bool:
        try:
            import sounddevice as sd
            from vosk import KaldiRecognizer, Model
        except ImportError as e:
            raise RuntimeError(
                "Wake-word needs 'vosk' + 'sounddevice' installed "
                "(see tools/install.sh)."
            ) from e
        if not os.path.isdir(config.VOSK_MODEL_DIR):
            raise RuntimeError(
                f"Vosk model not found at {config.VOSK_MODEL_DIR}. "
                "Download it per tools/install.sh."
            )
        model = _get_vosk_model()
        # Grammar-restricted recogniser: only the wake phrase can match,
        # which keeps false triggers down and CPU use low.
        grammar = json.dumps([self.wake_word])
        rec = KaldiRecognizer(model, SAMPLE_RATE, grammar)
        heard: queue.Queue[str] = queue.Queue()

        def callback(indata, frames, time_info, status):
            if rec.AcceptWaveform(bytes(indata)):
                heard.put(json.loads(rec.Result()).get("text", ""))

        with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=4000,
                               dtype="int16", channels=1, callback=callback):
            try:
                text = heard.get(timeout=timeout_s)
            except queue.Empty:
                return False
        return self.wake_word in text.lower()


def wait_for_button_or_key(timeout_s: float | None = None) -> bool:
    """Push-to-talk: GPIO button on the Pi, Enter key on a host.

    Returns True when pressed, False on timeout.
    """
    try:
        from gpiozero import Button
        button = Button(config.BUTTON_PIN, pull_up=True)
        return bool(button.wait_for_press(timeout=timeout_s))
    except Exception:
        pass
    # Host fallback: Enter key (with optional timeout via select).
    import select
    if timeout_s is None:
        input("Press Enter to talk... ")
        return True
    print(f"Press Enter to talk (or wait {timeout_s:.0f}s)... ", end="",
          flush=True)
    ready, _, _ = select.select([sys.stdin], [], [], timeout_s)
    if ready:
        sys.stdin.readline()
        return True
    print("timed out.")
    return False


# ---------------------------------------------------------------------------
# Speech-to-text (offline)
# ---------------------------------------------------------------------------

def transcribe_vosk(duration_s: float | None = None) -> str:
    """Record one utterance and transcribe it with Vosk (offline).

    STREAMING (fixed in the smoothness pass): the old version recorded
    a fixed 8 s first and only then fed the audio to Vosk, so every
    turn took at least 8 s even for a 2 s question. This version feeds
    each 0.25 s chunk to the recogniser as it arrives and stops early
    after ``STT_SILENCE_TIMEOUT_S`` of silence following speech (or at
    ``STT_MAX_DURATION_S``). Typical turn: ~2-3 s of speech + 2 s
    silence = ~4-5 s total, not 8 s fixed. Uses the cached model.
    """
    import time
    duration_s = duration_s if duration_s is not None else config.STT_MAX_DURATION_S
    try:
        import sounddevice as sd
        from vosk import KaldiRecognizer
    except ImportError as e:
        raise RuntimeError("STT needs 'vosk' + 'sounddevice'.") from e
    model = _get_vosk_model()
    rec = KaldiRecognizer(model, SAMPLE_RATE)
    rec.SetWords(False)
    text_parts: list[str] = []
    heard_speech = False
    silence_s = 0.0
    chunk_s = 4000 / SAMPLE_RATE  # 0.25 s per block
    stop = threading.Event()

    def callback(indata, frames_n, time_info, status):
        nonlocal heard_speech, silence_s
        if stop.is_set():
            return
        data = bytes(indata)
        if rec.AcceptWaveform(data):
            t = json.loads(rec.Result()).get("text", "")
            if t:
                text_parts.append(t)
                heard_speech = True
                silence_s = 0.0
        else:
            partial = json.loads(rec.PartialResult()).get("partial", "")
            if partial:
                heard_speech = True
                silence_s = 0.0
            else:
                silence_s += chunk_s
                if heard_speech and silence_s >= config.STT_SILENCE_TIMEOUT_S:
                    stop.set()

    with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=4000,
                           dtype="int16", channels=1, callback=callback):
        start = time.monotonic()
        while not stop.is_set() and time.monotonic() - start < duration_s:
            time.sleep(0.05)
    text_parts.append(json.loads(rec.FinalResult()).get("text", ""))
    return " ".join(" ".join(text_parts).split())


def transcribe_whisper(duration_s: float = 8.0) -> str:
    """Record one utterance and transcribe with Whisper tiny (offline).

    Slower than Vosk on the Pi Zero 2 W (~10 s+ per utterance) — use
    only if Vosk mis-hears you often. Whisper loads torch (~300+ MB
    RAM); on this board it is refused unless explicitly allowed with
    COMPANION_ALLOW_WHISPER=1, otherwise listen_once() falls back to
    Vosk instead of crashing / swapping.
    """
    if not config.WHISPER_ALLOWED:
        raise RuntimeError(
            "Whisper is disabled on the Pi Zero 2 W by default (torch "
            "needs ~300+ MB RAM). Set COMPANION_ALLOW_WHISPER=1 to allow "
            "it, or use Vosk (default).")
    try:
        import sounddevice as sd
        import whisper
    except ImportError as e:
        raise RuntimeError("Whisper STT needs 'openai-whisper'.") from e
    audio = sd.rec(int(duration_s * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=1, dtype="float32")
    sd.wait()
    model = whisper.load_model(config.WHISPER_MODEL)
    result = model.transcribe(audio.flatten(), fp16=False)
    return result.get("text", "").strip()


def listen_once() -> str:
    """Record one utterance and return the recognised text (offline STT)."""
    if config.STT_ENGINE == "whisper":
        if not config.WHISPER_ALLOWED:
            print("[stt] Whisper disabled on Pi Zero 2 W (needs ~300 MB "
                  "RAM for torch); using Vosk instead. Set "
                  "COMPANION_ALLOW_WHISPER=1 to allow Whisper.")
            return transcribe_vosk()
        return transcribe_whisper()
    return transcribe_vosk()


# ---------------------------------------------------------------------------
# Text-to-speech (offline)
# ---------------------------------------------------------------------------

def _speak_piper(text: str) -> None:
    voice = config.PIPER_VOICE
    if not os.path.isfile(voice):
        raise RuntimeError(f"Piper voice not found at {voice}.")
    piper = subprocess.Popen(
        [config.PIPER_BINARY, "--model", voice, "--output-raw"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    wav, _ = piper.communicate(text.encode("utf-8"))
    subprocess.run(["aplay", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-"],
                   input=wav, check=True, capture_output=True)


def _speak_espeak(text: str) -> None:
    subprocess.run(["espeak", "-s", "150", text], check=True,
                   capture_output=True)


def speak(text: str) -> str:
    """Speak ``text`` aloud. Returns the engine used ("piper"/"espeak").

    Piper first; espeak fallback. Raises RuntimeError if neither works.
    """
    if config.TTS_ENGINE == "piper":
        try:
            _speak_piper(text)
            return "piper"
        except Exception as e:
            print(f"[tts] Piper failed ({e}); falling back to espeak.")
    try:
        _speak_espeak(text)
        return "espeak"
    except Exception as e:
        raise RuntimeError(f"No working TTS engine (tried Piper, espeak): {e}") from e


# ---------------------------------------------------------------------------
# Demo / self-test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Voice pipeline self-test")
    p.add_argument("--say", default="Hello! I am Chitty, your desktop companion.",
                   help="text to speak")
    p.add_argument("--wake-test", action="store_true",
                   help="listen for the wake word once")
    args = p.parse_args()
    if args.wake_test:
        print(f"Listening for wake word: {config.WAKE_WORD!r} ...")
        print("heard:", WakeWordListener().wait(timeout_s=15))
    else:
        print("speaking via", speak(args.say))
