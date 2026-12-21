# Desktop Companion Robot — Compact (Pi Zero 2 W)

> **PCB warning — read before ordering:** the HAT PCB in `pcb/` is **unvalidated**.
> KiCad DRC/ERC was **not** run and **no Gerbers were generated** — open it in KiCad,
> run ERC then DRC, verify footprints, and export Gerbers before ordering.
> The reverse-polarity Schottky diode drops ~0.4 V, so use a **5.1–5.2 V** supply.
> Full details in [`pcb/README.md`](pcb/README.md).
>
> Face preview images are **not** in this repo (binary files) — regenerate them
> locally with `tools/render_face.py`.

A small desk companion robot with **real voice conversation**: wake word →
offline speech-to-text → LLM brain → offline text-to-speech — plus an
expressive OLED face and a pan-tilt head that looks at you. No cloud
needed for hearing or speaking; the *thinking* uses a cloud LLM by
default because this board can't run a smart LLM locally. No wheels,
no walking.

```
        ┌─────────────┐
        │  ┌───────┐  │   <- OLED face (SSD1306)
        │  │ ◕   ◕ │  │      blinking eyes
        │  └───────┘  │
        │   (o o)     │   <- head (pan + tilt)
        └──────┬──────┘
               │  <- neck / tilt servo
          ┌────┴────┐
          │  pan    │   <- base, Pi Zero 2 W inside
          │ servo   │
          └─────────┘
       5V 3A USB-C ──┘
```

## Voice pipeline (real conversation, not keywords)

```
  "Hey robot" ──► Vosk STT (offline) ──► LLM brain ──► Piper TTS (offline)
   (wake word)     on-device            cloud API by    on-device
  or push-button                       default *       (espeak fallback)
                                       see "Brain modes"
```

* The brain keeps **conversation history**, so follow-ups work:
  *"What's the weather in Hyderabad?" → "What about tomorrow?"* — the
  LLM sees the earlier turn and knows "tomorrow" means Hyderabad weather.
  Answers are generated fresh each time, not picked from a script.
* STT and TTS are **fully offline** (Vosk + Piper). Only the LLM call
  needs internet in the default mode.

## Brain modes (config switch in `pi/config.py`)

| Mode | Setting | What happens | Needs |
|---|---|---|---|
| **Cloud LLM (default)** | `LLM_MODE = "cloud"` | Real conversation via an OpenAI-compatible API | Internet + API key |
| Local LLM | `LLM_MODE = "local"` | Talks to a `llama.cpp` server on your LAN (a PC or Pi 5) | A machine on your network running the model |
| Rule-based fallback | automatic | Short scripted replies (time, joke, hello…) when no LLM is reachable | Nothing — always available |

The brain tries the configured mode first and **falls back automatically**:
cloud → local (if configured) → rules. If the Wi-Fi drops mid-chat,
the robot says so and keeps answering simple things instead of going
silent. The fallback is a safety net, not the product — the product is
the LLM.

### API key setup (no key is stored in this repo — ever)

1. Get a key from an OpenAI-compatible provider. Any of these work
   because the code speaks the OpenAI chat-completions format:
   OpenAI, Groq, OpenRouter, or a Gemini-compatible endpoint.
2. On the Pi, set it as an environment variable — **never paste it into
   a file in this repo**:
   ```bash
   export COMPANION_LLM_API_KEY="sk-..."
   ```
   To persist it, add that line to `~/.bashrc`, or put it in a `.env`
   file next to `pi/` (`.env` is in `.gitignore` — check before you
   commit). The code reads `COMPANION_LLM_API_KEY` first, then `.env`.
3. Pick the model/endpoint in `pi/config.py`:
   `LLM_MODEL = "gpt-4o-mini"` / `LLM_BASE_URL` for your provider.

### Cost note (estimates — check your provider's pricing page)

A small chat model costs roughly **₹0.05–0.30 per conversation turn**
(a few hundred tokens in, a short reply out). Casual desk use — say 30
short chats a day — lands around **₹50–150/month**. Groq's free tier
and OpenRouter's free models can make it ₹0 while their free tiers
last. STT, TTS, wake-word and the rule fallback cost nothing.

### Privacy note (plain)

- In cloud mode, **what you say is sent to your LLM provider** as text
  (after on-device STT) and comes back as text. Audio never leaves the
  Pi — STT runs locally, so no voice recordings are uploaded.
- Your provider's data-retention policy applies to the text; check it
  if that matters to you. Nothing in this project logs or uploads your
  conversations anywhere else.
- In local mode, text stays on your own network. In rule mode, nothing
  leaves the Pi at all.

## Design decision: Pi-only v1 (no ESP32)

**The Pi Zero 2 W does everything.** This was a deliberate choice, not a
shortcut:

- An SG90 servo needs only a **50 Hz PWM** signal (1–2 ms pulse). The Pi
  Zero 2 W has **hardware PWM on GPIO 12/13/18/19** (and `gpiozero` /
  `pigpio` software PWM on any pin). Jitter of a few tens of µs is
  invisible on a hobby servo doing slow, deliberate head moves.
- There is **no tight real-time loop** here: the head moves to a pose and
  holds it, the face updates at ~10 fps, speech is turn-based. Nothing
  needs sub-millisecond timing.
- One board = one 5V supply, one OS, one codebase, less wiring, ~₹800
  cheaper than adding an ESP32-S3 + level shifting + a serial link.

An ESP32-S3 would only earn its place if v2 needs always-on wake-word
while the Pi sleeps, or sub-ms servo jitter for fast tracking. It doesn't
for v1, so it's not in the build. If you add one later, the serial
protocol is sketched in `docs/esp32-v2-note.md` — but v1 code has no
dependency on it.

## Spec

| Item | Target |
|---|---|
| Size | ~10 × 10 × 10 cm (head ~6 cm wide, base ~9 cm diameter) |
| Weight | ~300–350 g assembled |
| Brain | Raspberry Pi Zero 2 W (quad-core ARM, 512 MB RAM) |
| Power | 5 V / 3 A USB-C (official Pi supply or equivalent). **Do not** power servos from the Pi's 5 V pin alone under load — see wiring. |
| Face | SSD1306 OLED, 128×64, 0.96" (1.3" also works, same driver) |
| Head | 2× SG90 micro servos, pan + tilt (see "Why two servos" below) |
| Voice | USB mic (or I2S mic), 3 W mini speaker via MAX98357A I2S amp |
| Vision | Pi Camera Module 3 (CSI) — face-follow is a working v1 module; any UVC USB webcam works as fallback |
| Input | Wake word ("hey robot") or push-to-talk button |
| Network | Wi-Fi on board. Hearing/speaking work offline; the default LLM brain needs internet. |

### Why two servos (pan + tilt), not one

Each SG90 is 9 g and 23×12×29 mm — the pair plus a printed bracket adds
~3 cm of height and ~₹150. Pan-only would save that, but a head that can
only swivel can't nod, look down at your desk, or follow a face that
moves vertically. Face-follow and nod/shake are the behaviours that make
it feel like a companion rather than a speaker with eyes, so both servos
stay. If you are desperate for height, drop the *tilt* servo and fix the
head at a slight downward tilt — `config.py` has a `TILT_ENABLED` flag
for exactly that.

## Parts list (India, approx — estimates, check before buying)

Prices are approximate Indian online prices (Dec 2026, incl. GST where
listed by sellers). Treat them as budgeting estimates, not quotes.

| # | Part | Qty | Est. price (₹) | Notes |
|---|---|---|---|---|
| 1 | Raspberry Pi Zero 2 W | 1 | 1,900 | The brain. Needs 2.54 mm GPIO header soldered (or buy WH version, ~₹2,300) |
| 2 | microSD card 32 GB, Class 10 / A1 | 1 | 350 | OS + Vosk model + Piper voice |
| 3 | SSD1306 OLED 128×64, 0.96", I2C | 1 | 250 | The face. 1.3" SH1106 variant ~₹350, needs a one-line driver change |
| 4 | SG90 micro servo 9 g | 2 | 300 | Pan + tilt (~₹150 each) |
| 5 | Pan-tilt bracket kit for SG90 (or 3D print) | 1 | 250 | Two-axis acrylic/printed bracket |
| 6 | Pi Camera Module 3 (standard) | 1 | 1,100 | Required — face-follow is a v1 feature. Any UVC USB webcam (~₹600) works as fallback instead |
| 7 | USB microphone (mini USB mic) | 1 | 350 | Or I2S MEMS mic (~₹250), more wiring |
| 8 | MAX98357A I2S amp + 3 W 4 Ω speaker | 1 | 350 | Or a cheap USB speaker (~₹300) |
| 9 | Push button (tactile, 6×6 mm) + 10 kΩ resistor | 1 | 30 | Push-to-talk |
| 10 | 5 V / 3 A USB-C power supply | 1 | 350 | Official Pi supply preferred |
| 11 | Micro-USB OTG adapter + USB hub (or USB-C hub) | 1 | 250 | Pi Zero has one micro-USB port |
| 12 | Jumper wires, M2.5 standoffs, screws | 1 set | 200 | |
| 13 | Small enclosure / 3D-printed shell | 1 | 300 | Or a 9 cm round base + head box from acrylic/foam board |
| | **Total (with Pi Camera Module 3)** | | **~₹5,980** | |
| | **Total (with USB webcam instead of Pi Camera)** | | **~₹5,480** | |

Nothing here needs to be imported; all parts are commonly stocked by
Indian Pi sellers (Robu, QuartzComponents, amzn.in sellers). The LLM
itself costs ~₹50–150/month at casual use (see cost note above) — or ₹0
on a free tier.

## Wiring

> A HAT PCB that replaces this breadboard wiring is designed in
> `pcb/` — `pcb/README.md` has the pin table, power budget and
> pre-power checklist. It is hand-authored and **not ERC/DRC-checked**
> yet (KiCad is not installed here); run ERC/DRC in KiCad before ordering.

Power first: the Pi Zero 2 W + servos + speaker can peak over 2 A.
**Power the servos from the 5 V supply directly (through a small
breadboard rail), not from the Pi's 5 V GPIO pin**, and join the grounds.
One supply, two rails: Pi rail and servo rail, common GND.

### Pin table (BCM numbering)

| Device | Pi Zero 2 W pin | Notes |
|---|---|---|
| OLED SSD1306 SDA | GPIO 2 (pin 3) | I2C1 |
| OLED SSD1306 SCL | GPIO 3 (pin 5) | I2C1 |
| OLED VCC / GND | 3V3 (pin 1) / GND (pin 6) | 3.3 V only |
| Pan servo signal | GPIO 12 (pin 32) | **Hardware PWM0** |
| Tilt servo signal | GPIO 13 (pin 33) | **Hardware PWM1** |
| Servo power | 5 V supply rail | Red wire, **not** Pi 5 V pin |
| Servo GND | Common GND (pin 6/9/14…) | Brown/black wire |
| Push-to-talk button | GPIO 17 (pin 11) → GND | Internal pull-up, active-low |
| MAX98357A BCLK | GPIO 18 (pin 12) | I2S |
| MAX98357A LRCLK | GPIO 19 (pin 35) | I2S |
| MAX98357A DIN | GPIO 21 (pin 40) | I2S |
| MAX98357A VIN / GND | 5 V / GND | |
| Pi Camera | CSI ribbon | Camera port |
| USB mic / webcam | USB OTG port | Via adapter/hub |

### Camera connection

**Pi Camera Module 3 (preferred, CSI ribbon):**

1. Power the Pi off. Find the `CAMERA` port on the Pi Zero 2 W — the
   small ribbon connector between the mini-HDMI port and the micro-USB
   power port.
2. Gently lift the black locking tab on the connector. Slide the
   camera ribbon in, contacts facing the board (check the small camera
   icon printed next to the connector on your board revision), until
   the white line on the ribbon meets the connector edge. Press the
   black tab back down to lock it. Never force it.
3. Connect the other end to the camera module the same way, enable the
   camera (`sudo raspi-config` → Interface Options → Camera, or
   `camera_auto_detect=1` in `config.txt`), reboot, and verify with
   `libcamera-hello --timeout 2000` or `python3 pi/camera_follow.py --test`.
4. Mount the module in the head, centred above or below the OLED, lens
   facing forward. Keep the ribbon slack — a taut ribbon tugs the head
   when the tilt servo moves.

**USB webcam (fallback):** plug any UVC webcam into the USB OTG hub.
It appears as `/dev/video0` with no driver install. Set
`CAMERA_SOURCE = "usb"` in `pi/config.py`. A 720p webcam is fine — the
code downscales frames to 320×240 for tracking. The webcam is bulkier
than the Camera Module, so the head box needs a bigger front cut-out.

### ASCII wiring diagram

```
  5V 3A USB-C supply
        │
        ├──► Pi Zero 2 W (USB-C power in)
        │
        └──► Servo power rail (5V) ──► SG90 pan (red), SG90 tilt (red)
                │
  Common GND ───┴──► Pi GND, servo GND (brown), OLED GND, amp GND

  Pi GPIO 2 (SDA) ──► OLED SDA        Pi GPIO 12 ──► pan servo (orange)
  Pi GPIO 3 (SCL) ──► OLED SCL        Pi GPIO 13 ──► tilt servo (orange)
  Pi 3V3          ──► OLED VCC        Pi GPIO 17 ──► button ──► GND
  Pi GPIO 18/19/21 ──► MAX98357A BCLK/LRCLK/DIN
  Pi CSI          ──► Camera Module 3
  Pi USB OTG      ──► hub ──► USB mic, (webcam)
```

## Assembly order

1. **Flash the OS.** Raspberry Pi OS Lite (64-bit) on the microSD,
   enable SSH + I2C + I2S + camera in `raspi-config` / `config.txt`.
   Run `tools/install.sh` on the Pi (see below).
2. **Set the LLM key** (see "API key setup" above) and pick a model in
   `pi/config.py`. Without a key the robot still works — it answers
   from the rule fallback and tells you the LLM is offline.
3. **Bench-test the face.** Wire the OLED only, run
   `python3 pi/face.py` — you should see blinking eyes. No servos yet.
4. **Bench-test the servos.** Wire one servo to the external 5 V rail,
   run `python3 pi/servos.py --test`. Check full sweep is smooth, then
   add the second. **Never power both servos from the Pi 5 V pin.**
5. **Build the base.** Mount the Pi in the base, pan servo vertical
   through the base top, tilt bracket + head box on top.
6. **Mount the head.** OLED in the front of the head box, camera above
   or below it, speaker inside the base (facing out/down).
7. **Wire audio + button.** I2S amp, USB mic, push-to-talk button.
8. **First run.** `python3 pi/main.py` — say "hey robot, what time is
   it", hear it answer, watch the eyes react.
9. **Face-follow check.** With the camera attached, run
   `python3 pi/camera_follow.py --test` — move your face side to side
   and watch the head track you. The OLED shows the "following" eyes
   (pupils turn toward you) while tracking.

## Software

```
pi/
  main.py          state machine: wake -> listen -> think -> speak (+ face + head)
  brain.py         LLM brain (cloud / local / rule fallback) + conversation history
  face.py          OLED face renderer (hardware-independent core + SSD1306 driver)
  servos.py        pan-tilt driver (gpiozero hardware PWM, mock fallback)
  speech.py        wake-word (Vosk spotting), Vosk/Whisper STT, Piper/espeak TTS
  camera_follow.py optional face-follow with OpenCV (Haar cascade)
  camera_follow.py face-follow (working v1 module): Picamera2 / USB
                   webcam capture, Haar face detection, pan-tilt tracking
  config.py        all tunables in one place (incl. LLM mode, key env var)
tools/
  install.sh       Pi setup: apt packages, Python deps, I2C/I2S enable
  render_face.py   render face expressions to PNGs (no hardware needed)
tests/
  test_brain.py    LLM brain: history/follow-ups, fallback chain (mocked HTTP)
  test_face.py     face renderer -> PNG files (runs anywhere)
  test_servos.py   servo commands against a mock (runs anywhere)
requirements.txt
docs/
  esp32-v2-note.md sketch of a future ESP32-S3 split (not used in v1)
```

Run on the Pi: `python3 pi/main.py`
Run tests anywhere: `python3 -m pytest tests/ -v` (or `bash tests/run_tests.sh`)

## Honest limitations

- **CPU/RAM — the big one:** The Pi Zero 2 W has 512 MB RAM and a
  quad-core Cortex-A53. **Offline STT (Vosk) and offline TTS (Piper)
  work on this board. A smart LLM does not.** A 1–3 B parameter model
  needs 1–3 GB of RAM just to load, before it generates a single token
  — the Zero 2 W can't do it. That's why the smart brain is a cloud
  API by default. A **fully offline smart LLM needs a Pi 5 (8 GB) or a
  Jetson** running `llama.cpp`; this project supports that as the
  "local" mode, talking to the bigger machine over your LAN — it is not
  a Pi Zero workload.
- **Latency:** expect **2–5 s** from end of speech to spoken reply in
  cloud mode (STT ~1 s, LLM round-trip 1–3 s, Piper ~1 s). Whisper tiny
  is more accurate than Vosk but too slow here (~10 s+ per utterance);
  Vosk `small-en-in` is the default. Piper TTS is fast enough; the
  `espeak` fallback sounds robotic.
- **Wake-word:** Vosk keyword spotting works but is not as robust as
  Porcupine/openWakeWord — it can miss the phrase in noise and
  occasionally false-trigger on similar sounds. Push-to-talk is the
  reliable path; treat wake-word as "works in a quiet room". Always-on
  listening also keeps one CPU core busy, which is why STT pauses it
  during replies.
- **No cloud-free smart answers in v1:** the offline fallback is
  rule-based (time, jokes, hello…) — deliberately simple, and it says
  so when it answers. If you need smart *and* offline, that's the
  Pi 5 / Jetson upgrade, not a config tweak.
- **No wheels, no walking:** this is a desk companion. It looks at you;
  it does not follow you around the room.
- **Servos are hobby grade:** SG90s jitter slightly and have ~180° of
  travel with dead bands at the ends. Keep targets inside ±60° pan /
  ±30° tilt (already clamped in `servos.py`).
- **OLED burn-in / size:** a 0.96" face is expressive but small — eyes
  only, no mouth animation beyond a speaking bar. A 1.3" display is a
  drop-in upgrade.
- **Face-follow limits:** tracking runs at ~5 fps on 320×240 frames —
  smooth enough for a head, not for fast motion. It pauses while the
  robot is listening or speaking so STT/TTS get the CPU, then resumes.
  The Haar cascade finds frontal faces well; it struggles with faces in
  profile, in low light, or partly covered. It follows the *largest*
  face, so in a group it picks the closest person.
- **Hearing:** a cheap USB mic in a noisy room will mis-hear. Keep the
  robot close and speak clearly; a mic array is a v2 upgrade.

## License / credit

Starter project built for personal use. Vosk, Piper, OpenCV, gpiozero
and luma.oled are their authors' work under their own licences — see
`requirements.txt` for links.
