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
        model = Model(config.VOSK_MODEL_DIR)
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

def transcribe_vosk(duration_s: float = 8.0) -> str:
    """Record one utterance and transcribe it with Vosk (offline)."""
    try:
        import sounddevice as sd
        from vosk import KaldiRecognizer, Model
    except ImportError as e:
        raise RuntimeError("STT needs 'vosk' + 'sounddevice'.") from e
    if not os.path.isdir(config.VOSK_MODEL_DIR):
        raise RuntimeError(f"Vosk model not found at {config.VOSK_MODEL_DIR}.")
    model = Model(config.VOSK_MODEL_DIR)
    rec = KaldiRecognizer(model, SAMPLE_RATE)
    rec.SetWords(False)
    frames: list[bytes] = []
    silence_chunks = 0
    max_silence = int(config.STT_SILENCE_TIMEOUT_S * SAMPLE_RATE / 4000)

    def callback(indata, frames_n, time_info, status):
        frames.append(bytes(indata))

    with sd.RawInputStream(samplerate=SAMPLE_RATE, blocksize=4000,
                           dtype="int16", channels=1, callback=callback):
        # Simple end-of-utterance: stop after max duration; Vosk partial
        # results drive the silence cut-off via a second pass below.
        import time
        time.sleep(duration_s)
    audio = b"".join(frames)
    # Feed in chunks so partial results can cut the utterance short.
    text = ""
    chunk = 4000 * 2  # 4000 int16 samples
    for i in range(0, len(audio), chunk):
        if rec.AcceptWaveform(audio[i:i + chunk]):
            text += json.loads(rec.Result()).get("text", "") + " "
        else:
            partial = json.loads(rec.PartialResult()).get("partial", "")
            if not partial:
                silence_chunks += 1
                if silence_chunks > max_silence and text.strip():
                    break
    text += json.loads(rec.FinalResult()).get("text", "")
    return " ".join(text.split())


def transcribe_whisper(duration_s: float = 8.0) -> str:
    """Record one utterance and transcribe with Whisper tiny (offline).

    Slower than Vosk on the Pi Zero 2 W (~10 s+ per utterance) — use
    only if Vosk mis-hears you often.
    """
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
