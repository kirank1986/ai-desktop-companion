# Module checks — one small script per module

When something doesn't work on the robot, don't guess: run the check
for that one module. Each script is standalone, prints one line per
sub-check (`[PASS]` / `[FAIL]` / `[SKIP]` / `[WARN]`), ends with a
verdict line, and exits **0 on PASS, 1 on FAIL**.

```
checks/
  _common.py          shared runner + test-audio helpers (not a check)
  check_oled.py       SSD1306 face, I2C 0x3C
  check_servos.py     pan/tilt SG90, GPIO 12/13 PWM
  check_camera.py     Pi Camera Module 3 / USB webcam + face detect
  check_mic.py        USB mic, 3 s record + level check
  check_speaker.py    MAX98357A I2S amp + speaker, 440 Hz tone
  check_speech.py     Vosk STT + Piper/espeak TTS
  check_brain.py      LLM brain: config, key, fallback chain
  check_power.py      under-voltage / throttling / temperature
  check_all.py        runs all of the above, prints a summary table
  output/             saved test files (created on first run, gitignored)
```

## How to run

On the Pi (real hardware):

```bash
python3 checks/check_oled.py        # one module
python3 checks/check_all.py         # everything, in order
python3 checks/check_all.py --only oled,servos   # just two modules
```

On a laptop / host (no Pi hardware) — mock mode simulates the device
but still exercises the real logic (rendering, clamping, parsing):

```bash
python3 checks/check_oled.py --mock
python3 checks/check_all.py --mock
```

Extra options:

```bash
python3 checks/check_camera.py --mock --frames 10   # capture 10 frames
python3 checks/check_mic.py --seconds 5             # record 5 s
python3 checks/check_speech.py --live               # also transcribe 3 s live
python3 checks/check_brain.py --live                # also spend ONE real LLM call
```

## What PASS looks like

```
[PASS] I2C bus /dev/i2c-1 present
[PASS] OLED answers at 0x3C
[PASS] all 8 expressions render at 128x64
[PASS] blink changes the frame (eyes open vs closed)
[PASS] frames pushed to the real display
PASS: oled (HARDWARE) — all sub-checks passed (0 skipped, 0 warning(s))
```

A `[WARN]` is not a failure — it is something to look at (e.g. no API
key set, so the brain will answer from rules; or no face in the camera
frame). A `[SKIP]` means that sub-check could not run in this mode
(e.g. the live LLM call without `--live`).

**Camera check and the v1 lite build:** the v1 robot has no camera,
so `check_camera.py` **SKIPs** (exit 0) when the camera is disabled in
config — a missing camera is not a failure in the lite build.
`check_all.py` reports the module as `SKIP` in its summary. To test
the camera logic, enable it first:
`COMPANION_CAMERA_ENABLED=1 python3 checks/check_camera.py --mock`
(or fit a camera and run `python3 pi/main.py --camera`).

## Order of debugging

Run the checks in this order when the robot misbehaves — power first,
because a weak supply makes every other module flaky:

1. `check_power.py` — under-voltage is the #1 cause of random reboots,
   servo glitches and SD-card corruption.
2. `check_oled.py`, `check_servos.py` — face + head.
3. `check_camera.py` — vision / face-follow.
4. `check_mic.py`, `check_speaker.py` — ears + voice.
5. `check_speech.py`, `check_brain.py` — understanding + thinking.

## Common failures and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| `I2C bus /dev/i2c-1 present` FAIL | I2C not enabled | `sudo raspi-config nonint do_i2c 0`, reboot |
| `OLED answers at 0x3C` FAIL, scan empty | Wiring / power | SDA=GPIO2, SCL=GPIO3, VCC=**3V3** (not 5V), GND. Some modules are 0x3D — set `OLED_I2C_ADDRESS` in `pi/config.py` |
| `OLED answers at 0x3C` FAIL, scan shows another address | Wrong address | Same as above — use the address the scan found |
| Servos don't move / buzz | Servo power | Servos must run from the **external 5 V rail**, not the Pi 5 V pin. On the HAT, JP1 must be on **1–2**. Buzzing at an end-stop = bracket straining the servo, re-centre it mechanically |
| Servos jitter | Weak supply / shared rail | See `check_power.py` — a sagging 5 V rail shows up as under-voltage |
| `camera opens` FAIL (Picamera) | CSI ribbon / config | Ribbon seated, contacts facing the board; `camera_auto_detect=1` in `/boot/firmware/config.txt`; `libcamera-hello --timeout 2000` |
| `camera opens` FAIL (USB) | No video device | `ls /dev/video*` — if empty, try another USB port / hub; set `CAMERA_SOURCE = "usb"` in `pi/config.py` |
| `no face detected` WARN | Nobody in frame / low light | Stand in front of the camera, add light, face the camera (Haar finds frontal faces, not profiles) |
| Mic: `no input device` FAIL | Hub / adapter | `arecord -l` — if nothing is listed, the OTG hub/adapter is the suspect, not the mic |
| Mic: recording silent | Muted / wrong device | `alsamixer` — unmute, select the USB mic as default input; speak closer |
| Mic: clipping WARN | Gain too high | Lower mic gain in `alsamixer` |
| Speaker: `I2S enabled` FAIL | Overlay off | Add `dtparam=i2s=on` to config.txt, reboot (or run `tools/install.sh`) |
| Speaker: `aplay lists an audio card` FAIL | Amp wiring | BCLK=GPIO18, LRCLK=GPIO19, DIN=GPIO21, VIN=5V, GND; `aplay -l` should list a card |
| STT: `Vosk model not found` FAIL | Model not downloaded | Run `tools/install.sh` (downloads ~40 MB model to `~/vosk-model-small-en-in-0.4`) |
| TTS: no engine FAIL | Piper voice / espeak missing | Run `tools/install.sh` for the Piper voice, or `sudo apt install espeak-ng` |
| Brain: `no API key` WARN | Key not set | `export COMPANION_LLM_API_KEY="sk-…"` (see main README) — the robot still works on rules, just not smart |
| Brain: `live LLM call` FAIL | Key / network / quota | Check the key, Wi-Fi, and your provider's free-tier limits |
| Power: under-voltage FAIL | Weak supply / thin cable | Official 5 V / 3 A supply + a good USB-C cable. On the HAT, the Schottky diode drops ~0.4 V — use a 5.1–5.2 V supply (see `pcb/README.md`) |
| Power: temperature FAIL | Overheating | Ventilation / small heatsink; the Zero 2 W throttles above 80 °C |

## Mock mode — what it does and does not prove

`--mock` verifies the **logic**: the face renderer, servo clamping and
sweep math, throttled-bit parsing, WAV analysis, the brain's fallback
chain, and that every script runs end-to-end and exits correctly.
It does **not** prove the hardware works — a mock PASS for the OLED
does not mean a real OLED is wired correctly. Real-hardware checks
must be run on the Pi; their verdict line says `(HARDWARE)` instead
of `(MOCK)` so you can tell them apart.

## Tests

The check scripts' logic is covered by pytest (mock mode, no hardware):

```bash
PYTHONPATH=~/.local/lib/python3.12/site-packages python3 -m pytest tests/test_checks.py -v
# or simply:  bash tests/run_tests.sh   (runs the whole suite)
```

Saved test artefacts (recordings, frames, tones) land in
`checks/output/` — that directory is gitignored; listen to
`mic_sample.wav` / `speaker_tone.wav` there to confirm by ear.
