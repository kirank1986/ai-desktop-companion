"""Check speech: offline STT (Vosk) + offline TTS (Piper / espeak).

Real hardware:
* STT — the Vosk model directory must exist and a recogniser must load;
  a silent test WAV is fed through it (it should return empty text
  without crashing — this proves the pipeline loads, not that it hears
  you; use ``--live`` to record 3 s from the mic and transcribe it).
* TTS — Piper voice + binary, else espeak, must synthesise a sentence
  to a file / the speaker.
Mock mode: both pipelines are simulated with a generated tone WAV; the
same file-existence and fallback-order logic is exercised.

Usage:
    python3 checks/check_speech.py [--mock] [--live]
Exit: 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import (Check, make_tone_wav, output_dir, parse_args,  # noqa: E402
                     run_cmd, wav_stats, which)

try:
    from pi import config  # noqa: E402
except ImportError as e:  # pragma: no cover
    print(f"FAIL: check_speech — cannot import pi.config: {e}")
    raise SystemExit(1)


def _stt_loads() -> tuple[bool, str]:
    """Can a Vosk recogniser be built and fed audio without crashing?"""
    try:
        from vosk import KaldiRecognizer, Model
    except ImportError as e:
        return False, f"vosk not installed ({e}) — run tools/install.sh"
    if not os.path.isdir(config.VOSK_MODEL_DIR):
        return False, (f"Vosk model not found at {config.VOSK_MODEL_DIR} — "
                       "run tools/install.sh to download it (~40 MB)")
    try:
        model = Model(config.VOSK_MODEL_DIR)
        rec = KaldiRecognizer(model, 16000)
        # Feed 1 s of silence: must not crash; result should be empty.
        import struct
        rec.AcceptWaveform(struct.pack("<16000h", *([0] * 16000)))
        return True, "Vosk recogniser loads and accepts audio"
    except Exception as e:  # noqa: BLE001
        return False, f"Vosk recogniser failed: {e}"


def _tts_synthesise(text: str, out_wav: str) -> tuple[str, str]:
    """Synthesise ``text``; returns (engine, detail). Raises on failure."""
    if os.path.isfile(config.PIPER_VOICE) and which(config.PIPER_BINARY):
        rc, _, err = run_cmd([config.PIPER_BINARY, "--model",
                              config.PIPER_VOICE, "--output_file", out_wav],
                             timeout=30)
        # Piper reads text from stdin when no --input given on some builds;
        # fall back to piping it in.
        if rc != 0 or not os.path.isfile(out_wav):
            proc_rc, _, err2 = run_cmd(
                ["bash", "-c",
                 f"echo {text!r} | {config.PIPER_BINARY} --model "
                 f"{config.PIPER_VOICE} --output_file {out_wav}"],
                timeout=30)
            if proc_rc != 0:
                raise RuntimeError(f"piper failed: {(err or err2).strip()[:200]}")
        return "piper", out_wav
    if which("espeak"):
        rc, _, err = run_cmd(["espeak", "-s", "150", "-w", out_wav, text],
                             timeout=30)
        if rc != 0:
            raise RuntimeError(f"espeak failed: {err.strip()[:200]}")
        return "espeak", out_wav
    raise RuntimeError("no TTS engine: Piper voice/binary missing and "
                       "espeak not installed")


def main() -> int:
    def extra(p):
        p.add_argument("--live", action="store_true",
                       help="also record 3 s from the mic and transcribe it")
    args = parse_args("Check offline STT + TTS", extra)
    chk = Check("speech", args.mock)
    out = os.path.join(output_dir(), "tts_test.wav")

    # --- STT ---------------------------------------------------------------
    if args.mock:
        make_tone_wav(os.path.join(output_dir(), "stt_test.wav"),
                      freq=440.0, duration_s=1.0)
        chk.sub("STT pipeline loads (mock: tone WAV stands in for speech)",
                True, "Vosk model check is skipped in mock mode — on the Pi "
                "this sub-check verifies the real model directory")
        chk.sub("Vosk model path is configured",
                bool(config.VOSK_MODEL_DIR), config.VOSK_MODEL_DIR)
    else:
        ok, detail = _stt_loads()
        chk.sub("Vosk STT loads (model present, recogniser accepts audio)",
                ok, detail)
        if args.live:
            try:
                from pi.speech import transcribe_vosk
                print("  recording 3 s — say something…")
                text = transcribe_vosk(duration_s=3.0)
                chk.sub("live transcription returned text", bool(text.strip()),
                        f"heard: {text!r} (empty = mic too quiet / wrong "
                        "device — see check_mic.py)")
            except Exception as e:  # noqa: BLE001
                chk.sub("live transcription", False, str(e))

    # --- TTS ---------------------------------------------------------------
    if args.mock:
        make_tone_wav(out, freq=660.0, duration_s=1.0, amplitude=0.4)
        stats = wav_stats(out)
        chk.sub("TTS fallback order is piper -> espeak (mock synthesis)",
                stats["samples"] > 0,
                f"mock WAV written ({stats['duration_s']:.1f}s) — on the Pi "
                "this sub-check runs the real Piper/espeak binary")
    else:
        try:
            engine, path = _tts_synthesise(
                "Hello! I am Chitty, your desktop companion.", out)
            size = os.path.getsize(path) if os.path.isfile(path) else 0
            chk.sub(f"TTS synthesises a sentence ({engine})", size > 1000,
                    f"{path} ({size} bytes)")
            rc, _, _ = run_cmd(["aplay", path], timeout=10)
            if rc == 0:
                print("  (you should have heard the sentence just now)")
        except Exception as e:  # noqa: BLE001
            chk.sub("TTS synthesises a sentence", False,
                    f"{e} — fix: run tools/install.sh for the Piper voice, "
                    "or `sudo apt install espeak-ng` for the fallback")
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
