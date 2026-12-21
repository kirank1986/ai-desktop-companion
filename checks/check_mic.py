"""Check the microphone: USB mic input (16 kHz mono).

Real hardware: lists input devices, records 3 s, and checks the level
— too quiet means the mic is muted / the wrong device is default;
clipping means the gain is too high. The recording is saved so you can
listen to it. Mock mode: a synthetic 440 Hz tone + noise WAV is
generated and the same RMS / clipping analysis runs on it.

Usage:
    python3 checks/check_mic.py [--mock] [--seconds N]
Exit: 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import (Check, make_tone_wav, output_dir, parse_args,  # noqa: E402
                     run_cmd, wav_stats)

SAMPLE_RATE = 16000


def _record_sounddevice(path: str, seconds: float) -> None:
    import sounddevice as sd
    import numpy as np
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=1, dtype="int16")
    sd.wait()
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(np.asarray(audio).tobytes())


def _record_arecord(path: str, seconds: float) -> None:
    rc, _, err = run_cmd(["arecord", "-D", "default", "-f", "S16_LE",
                          "-r", str(SAMPLE_RATE), "-c", "1",
                          "-d", str(int(seconds)), path],
                         timeout=seconds + 10)
    if rc != 0:
        raise RuntimeError(f"arecord failed: {err.strip()}")


def main() -> int:
    def extra(p):
        p.add_argument("--seconds", type=float, default=3.0,
                       help="seconds to record (default 3)")
    args = parse_args("Check the USB microphone", extra)
    chk = Check("mic", args.mock)
    out = os.path.join(output_dir(), "mic_sample.wav")

    if args.mock:
        make_tone_wav(out, freq=440.0, duration_s=args.seconds,
                      sample_rate=SAMPLE_RATE, amplitude=0.4, noise=0.02)
        stats = wav_stats(out)
        chk.sub("synthetic recording written", stats["samples"] > 0, out)
        chk.sub("level is audible, not silent (RMS > 0.01)",
                stats["rms"] > 0.01, f"RMS={stats['rms']:.3f}")
        chk.sub("no clipping (clipped samples < 1%)",
                stats["clipping"] < 0.01, f"clipping={stats['clipping']:.1%}")
        return chk.finish()

    # --- real hardware -----------------------------------------------------
    # 1. An input device must exist.
    devices = ""
    try:
        import sounddevice as sd
        devices = str(sd.query_devices())
        inputs = [d for d in sd.query_devices()
                  if d.get("max_input_channels", 0) > 0]
        chk.sub(f"input device(s) found ({len(inputs)})", len(inputs) > 0,
                "fix: plug the USB mic in via the OTG hub; check with "
                "`arecord -l` — if nothing is listed, the hub/adapter is "
                "the suspect, not the mic")
    except Exception as e:  # noqa: BLE001
        chk.sub("sounddevice lists input devices", False,
                f"{e} — fix: pip install sounddevice, or use arecord")
        inputs = []
    if not inputs:
        rc, out_txt, _ = run_cmd(["arecord", "-l"], timeout=5)
        chk.sub("arecord -l lists a capture device",
                rc == 0 and "card" in out_txt.lower(),
                "no capture hardware found at all")

    # 2. Record and analyse.
    try:
        _record_sounddevice(out, args.seconds)
        method = "sounddevice"
    except Exception as e:  # noqa: BLE001
        print(f"  sounddevice record failed ({e}); trying arecord…")
        try:
            _record_arecord(out, args.seconds)
            method = "arecord"
        except Exception as e2:  # noqa: BLE001
            chk.sub("record 3 s of audio", False, str(e2))
            return chk.finish()
    stats = wav_stats(out)
    chk.sub(f"recorded {stats['duration_s']:.1f}s via {method}",
            stats["samples"] > 0, out)
    chk.sub("recording is not silent (RMS > 0.005) — speak during the test",
            stats["rms"] > 0.005,
            f"RMS={stats['rms']:.4f} — fix: mic muted? `alsamixer`, pick "
            "the USB mic as default input; speak louder / closer")
    if stats["clipping"] >= 0.05:
        chk.warn("recording is clipping",
                 f"{stats['clipping']:.0%} samples at full scale — lower "
                 "the mic gain in alsamixer")
    else:
        chk.sub("no significant clipping (< 5%)", True,
                f"clipping={stats['clipping']:.1%}")
    print(f"  listen back with: aplay {out}")
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
