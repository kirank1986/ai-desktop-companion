"""Check the speaker: MAX98357A I2S amp + 3 W speaker.

Real hardware: I2S must be enabled in boot config, an audio card must
be listed by ``aplay -l``, and a 440 Hz test tone must play (you should
hear it — this script cannot hear for you, so it checks that ``aplay``
exits cleanly and the tone file is valid). Mock mode: the tone file is
generated and its frequency is verified by zero-crossing analysis.

Usage:
    python3 checks/check_speaker.py [--mock]
Exit: 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import (Check, estimate_tone_freq, make_tone_wav,  # noqa: E402
                     output_dir, parse_args, run_cmd, wav_stats)


def _i2s_enabled() -> bool:
    for path in ("/boot/firmware/config.txt", "/boot/config.txt"):
        try:
            with open(path) as f:
                if "dtparam=i2s=on" in f.read():
                    return True
        except OSError:
            continue
    return False


def main() -> int:
    args = parse_args("Check the I2S speaker")
    chk = Check("speaker", args.mock)
    out = os.path.join(output_dir(), "speaker_tone.wav")
    make_tone_wav(out, freq=440.0, duration_s=1.0, amplitude=0.5)
    stats = wav_stats(out)
    freq = estimate_tone_freq(out)
    chk.sub("test tone generated (440 Hz, 1 s)",
            stats["samples"] > 0 and abs(freq - 440) < 30,
            f"measured ~{freq:.0f} Hz, RMS={stats['rms']:.2f}")

    if args.mock:
        chk.sub("tone file is playable WAV", stats["duration_s"] >= 0.9, out)
        return chk.finish()

    # --- real hardware -----------------------------------------------------
    chk.sub("I2S enabled (dtparam=i2s=on in config.txt)", _i2s_enabled(),
            "fix: add dtparam=i2s=on to /boot/firmware/config.txt "
            "(or run bash tools/install.sh) and reboot")
    rc, cards, _ = run_cmd(["aplay", "-l"], timeout=5)
    chk.sub("aplay lists an audio card", rc == 0 and "card" in cards.lower(),
            "fix: install alsa-utils; check the MAX98357A wiring "
            "(BCLK=GPIO18, LRCLK=GPIO19, DIN=GPIO21, VIN=5V, GND)")
    if rc == 0:
        rc2, _, err = run_cmd(["aplay", out], timeout=10)
        chk.sub("test tone played (aplay exit 0)", rc2 == 0,
                err.strip()[:200] if rc2 != 0 else
                "you should have heard a 440 Hz tone for 1 second")
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
