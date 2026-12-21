# Desktop Companion Robot — Compact (Pi Zero 2 W)

A small desk companion robot with **real voice conversation**: wake word →
offline speech-to-text → LLM brain → offline text-to-speech — plus an
expressive OLED face and a pan-tilt head that nods, shakes and turns
toward sound. No cloud needed for hearing or speaking; the *thinking*
uses a cloud LLM by default because this board can't run a smart LLM
locally. No wheels, no walking.

> **v1 starts WITHOUT a camera** — the smoothest + cheapest first
> build. What works: voice AI ("Hey Chitty"), OLED face, pan-tilt
> servos, nod/shake, and sound-reactive head turns. What is lost for
> now: face-follow, person detection and vision features. A camera can
> be added later as a plug-in — the code and the housing already
> support it, no rebuild needed. See
> ["Adding the camera later"](#adding-the-camera-later).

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
  "Hey Chitty" ──► Vosk STT (offline) ──► LLM brain ──► Piper TTS (offline)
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
| **Cloud LLM (default)** | `LLM_MODE = "cloud"` | Real conversation via Groq (free tier, ~0.5 s/turn), falling back to Gemini (free tier) if Groq fails | Internet + API key(s) |
| Local LLM | `LLM_MODE = "local"` | Talks to a `llama.cpp` server on your LAN (a PC or Pi 5) | A machine on your network running the model |
| Rule-based fallback | automatic | Short scripted replies (time, joke, hello…) when no LLM is reachable | Nothing — always available |

The brain tries the configured mode first and **falls back automatically**:
cloud (Groq) → cloud fallback (Gemini) → local (if configured) → rules.
If the Wi-Fi drops mid-chat, the robot says so and keeps answering simple
things instead of going silent. The fallback is a safety net, not the
product — the product is the LLM.

### API key setup (no key is stored in this repo — ever)

1. Get a **Groq** key (free tier, console.groq.com) — the default
   provider. It is the fastest free tier (~0.5 s per turn) with model
   `llama-3.3-70b-versatile`.
2. Optionally get a **Gemini** key (free tier, Google AI Studio) as the
   fallback — used only if the Groq call fails. Leave it unset to skip
   that step; the brain then falls back to local/rules instead.
3. On the Pi, set the key(s) as environment variables — **never paste
   them into a file in this repo**:
   ```bash
   export COMPANION_LLM_API_KEY="gsk-..."            # Groq (primary)
   export COMPANION_LLM_FALLBACK_API_KEY="AIza..."   # Gemini (fallback, optional)
   ```
   To persist them, add those lines to `~/.bashrc`, or put them in a
   `.env` file next to `pi/` (`.env` is in `.gitignore` — check before
   you commit). The code reads the environment first, then `.env`.
   See `.env.example` for the full list.
4. Pick the model/endpoint in `pi/config.py`:
   `LLM_MODEL = "llama-3.3-70b-versatile"` /
   `LLM_BASE_URL = "https://api.groq.com/openai/v1"` for Groq, and the
   `LLM_FALLBACK_*` settings for Gemini. Any OpenAI-compatible provider
   works (OpenAI, Groq, OpenRouter, Gemini-compat) — just change the
   base URL and model.

### Cost note (estimates — check your provider's pricing page)

The default brain is **₹0 on Groq's free tier** (~0.5 s per turn),
with Gemini's free tier as the backup — also ₹0. A paid small chat
model costs roughly **₹0.05–0.30 per conversation turn** (a few hundred
tokens in, a short reply out). Casual desk use — say 30 short chats a
day — lands around **₹50–150/month** on a paid model. STT, TTS,
wake-word and the rule fallback cost nothing.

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
| Vision | **None in v1** — face-follow is a later add-on (Pi Camera Module 3 or USB webcam, see "Adding the camera later"); the code and housing already support it |
| Input | Wake word ("hey chitty") or push-to-talk button |
| Network | Wi-Fi on board. Hearing/speaking work offline; the default LLM brain needs internet. |

### Why two servos (pan + tilt), not one

Each SG90 is 9 g and 23×12×29 mm — the pair plus a printed bracket adds
~3 cm of height and ~₹150. Pan-only would save that, but a head that can
only swivel can't nod, look down at your desk, or turn toward a sound.
Nod/shake and sound-reactive head turns are the behaviours that make
it feel like a companion rather than a speaker with eyes, so both servos
stay. (Face-follow needs a camera — a later add-on, see below.) If you
are desperate for height, drop the *tilt* servo and fix the
head at a slight downward tilt — `config.py` has a `TILT_ENABLED` flag
for exactly that.

## Parts list (India, approx — estimates, check before buying)

Prices are approximate Indian online prices (Dec 2026, incl. GST where
listed by sellers). Treat them as budgeting estimates, not quotes.

| # | Part | Qty | Est. price (₹) | Notes |
|---|---|---|---|---|
| 1 | Raspberry Pi Zero 2 W **WH version** (pre-soldered GPIO header) | 1 | 2,300 | The brain. **Buy the WH version — no soldering.** A plain Zero 2 W (~₹1,900) needs a header soldered on, so don't buy that one unless you can get the header fitted for you. |
| 2 | microSD card 32 GB, Class 10 / A1 | 1 | 350 | OS + Vosk model + Piper voice |
| 3 | SSD1306 OLED 128×64, 0.96", I2C | 1 | 250 | The face. 1.3" SH1106 variant ~₹350, needs a one-line driver change |
| 4 | SG90 micro servo 9 g | 2 | 300 | Pan + tilt (~₹150 each) |
| 5 | Pan-tilt bracket kit for SG90 (or 3D print) | 1 | 250 | Two-axis bracket — now 3D-printed as `tilt_bracket.stl` + turntable in `housing/`; no separate kit needed if printing the housing |
| 6 | Pi Camera Module 3 (standard) — **LATER / optional, NOT for v1** | 1 | ~₹3,000–3,300 (real price — see `SHOPPING_LIST.md` §10) | Only when adding the camera later; any UVC USB webcam (~₹600) works as fallback instead |
| 7 | USB microphone (mini USB mic) | 1 | 350 | Or I2S MEMS mic (~₹250), more wiring |
| 8 | MAX98357A I2S amp + 3 W 4 Ω speaker, **28 mm diameter** | 1 | 350 | Or a cheap USB speaker (~₹300). **28 mm, not 40 mm** — a 40 mm speaker does not fit the 34 mm-tall housing base (see `housing/README.md` fit risk #4) |
| 9 | Push button (tactile, 6×6 mm) + 10 kΩ resistor | 1 | 30 | Push-to-talk |
| 10 | 5 V / 3 A USB-C power supply | 1 | 350 | Official Pi supply preferred |
| 11 | Micro-USB OTG adapter + USB hub (or USB-C hub) | 1 | 250 | Pi Zero has one micro-USB port |
| 12 | Jumper wires, M2.5 standoffs, screws | 1 set | 200 | Housing fasteners itemised in `housing/README.md` (M2/M2.5/M3 screws, Ø3 pin, 4× M8 ballast nuts, zip ties, rubber feet) — ~₹200–300 |
| 13 | Small enclosure / 3D-printed shell | 1 | 300 | 3D-printed housing in `housing/` — 100×100×109 mm, PLA, ~180–220 g printed; see `housing/README.md` for print settings |
| | **Total — v1 without camera (the first build)** | | **~₹5,900** | Voice AI, OLED face, pan-tilt head — no camera |
| | **Total — v1 + USB webcam later** | | **~₹6,600** | Adds a UVC webcam for face-follow |
| | **Total — v1 + Pi Camera Module 3 later** | | **~₹9,250** | Adds Camera Module 3 + Zero CSI cable (~₹3,300) |

Nothing here needs to be imported; all parts are commonly stocked by
Indian Pi sellers (Robu, QuartzComponents, amzn.in sellers). The LLM
itself costs **₹0** on the Groq/Gemini free tiers (see cost note above).
Full itemised totals are in `SHOPPING_LIST.md`.

## Assembly — wiring only, no soldering

**Kiran does wiring only — no soldering, no complex assembly.** Every
connection in this build is plug-in: Dupont jumper wires, JST / servo
plugs, USB, and the CSI ribbon. Nothing needs a soldering iron.

- **Pi:** buy the **Pi Zero 2 W WH** — the GPIO header comes
  pre-soldered. Do not buy a bare Zero 2 W.
- **OLED:** buy a module with a 4-pin JST/Dupont header already fitted
  (most SSD1306 modules sold in India come with one). Plug the 4 wires
  straight onto the Pi GPIO pins — no soldering.
- **Servos:** SG90s come with a 3-pin female plug already fitted.
  Plug it straight onto the header / Dupont wires.
- **MAX98357A amp:** buy the ready-made module board (with header pins
  fitted), not the bare IC. Plug in Dupont wires; speaker wires go to
  its screw terminal (tighten with a small screwdriver, no solder).
- **Button:** buy a tactile button on a small breakout board, or use a
  Dupont wire to a push-button with pre-crimped leads.
- **Camera:** not in v1 — nothing to connect yet. The housing already
  has the camera hole in the head front panel. When you add one later,
  it's a CSI ribbon — lift the black tab, slide the ribbon in, press
  the tab down. No tools. See "Adding the camera later" below.
- **Mic / webcam:** USB — plug in via the OTG adapter/hub.
- **Power:** USB-C cable — plug in.

**What is NOT wiring-only (optional, skip it):** the HAT PCB in
`pcb/` needs its header and SMD parts soldered (or ordered assembled
from JLCPCB — see `pcb/README.md`). You do **not** need the HAT at
all: the breadboard/Dupont wiring below works exactly the same, and
that is the recommended build. Only order the HAT if you want a tidy
board later, and order it **assembled** — do not solder it yourself.

### Plug-in wiring table (cable colours / pin order)

Use female-to-female Dupont wires. Plug each wire onto the Pi pin
listed, then onto the module pin listed. Double-check colours before
powering on — swapping 3V3 and GND is the one mistake that can kill
a module.

| Peripheral | Module pin (in order) | Wire colour* | Pi pin (BCM) |
|---|---|---|---|
| OLED SSD1306 | VCC, GND, SCL, SDA | red, black, yellow, green | 3V3 (pin 1), GND (pin 6), GPIO 3 (pin 5), GPIO 2 (pin 3) |
| Pan servo SG90 | signal (orange), 5V (red), GND (brown) | orange, red, brown | GPIO 12 (pin 32), **servo 5V rail**, GND (pin 9) |
| Tilt servo SG90 | signal (orange), 5V (red), GND (brown) | orange, red, brown | GPIO 13 (pin 33), **servo 5V rail**, GND (pin 9) |
| Push button | one leg → GPIO, other leg → GND | any | GPIO 17 (pin 11), GND (pin 14) |
| MAX98357A amp | VIN, GND, BCLK, LRCLK, DIN, SD | red, black, blue, white, green, yellow | 5V (pin 2), GND (pin 6), GPIO 18 (pin 12), GPIO 19 (pin 35), GPIO 21 (pin 40), GPIO 26 (pin 37) |
| Speaker | OUT+ / OUT− screw terminal | red / black | to amp module only (not to the Pi) |
| Camera Module 3 (later add-on) | CSI ribbon | — | CSI port (contacts facing the board) |
| USB mic / webcam | USB plug | — | USB OTG port via adapter/hub |
| Power | USB-C cable | — | Pi USB-C power port |

\* Colours are the usual Dupont / servo lead colours — if your wires
are different colours, follow the **pin names**, not the colours.
Servo power: the red servo wires go to the **5V supply rail**
(a small breadboard rail fed from the USB-C supply), **not** to the
Pi's 5V GPIO pin. All grounds join together on that rail.

## Wiring

> A HAT PCB that replaces this breadboard wiring is finalised in
> `pcb/` — `pcb/README.md` has the pin table, power budget and
> pre-power checklist. **Status: FINAL — ready to order.** KiCad 8,
> **ERC: 0 violations, DRC: 0 violations**, Gerbers + drill files in
> `pcb/gerbers/`, ready to upload to JLCPCB. **~₹576 per HAT**
> (1 PCB from a 5-pack + parts + wiring kit). SMD parts need JLCPCB
> assembly — order it assembled; for you it stays wiring-only, no
> soldering. Schematic / PCB layout PDFs are in the local `pcb/`
> folder (not in the repo — the push tool rejects binary files).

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
| Pi Camera (later add-on) | CSI ribbon | Camera port |
| USB mic / webcam | USB OTG port | Via adapter/hub |

### Adding the camera later

The v1 build has no camera — but nothing needs rebuilding when you
want one. The face-follow code (`pi/camera_follow.py`), the
`--camera` flag, the camera check (`checks/check_camera.py`) and the
housing (Ø10 camera hole in `head_front`, camera posts, CSI ribbon
slot) are all already in place.

1. **Buy:** Pi Camera Module 3 (standard, ~₹3,000–3,300) **+ Pi Zero
   CSI cable, 30 cm** (~₹150–250). The Module 3 ships with a 15-pin
   cable for full-size Pi boards — the Pi Zero 2 W needs its own
   smaller Zero CSI cable, and the long 30 cm one, not the short one
   (the housing needs the slack loop for ±60° pan). Cheaper
   alternative: any UVC USB webcam (~₹600) — bulkier, needs a bigger
   head cut-out, no CSI cable needed.
2. **Fit it:** power the Pi off. Mount the module in the head, centred
   above or below the OLED, lens through the Ø10 hole in `head_front`
   (M2 screws, holes 21 mm apart). Find the `CAMERA` port on the Pi
   Zero 2 W — the small ribbon connector between the mini-HDMI port
   and the micro-USB power port. Gently lift the black locking tab,
   slide the ribbon in, contacts facing the board, until the white
   line on the ribbon meets the connector edge. Press the black tab
   back down to lock it. Never force it. Keep the ribbon slack — a
   taut ribbon tugs the head when the tilt servo moves.
3. **Enable the camera** (`sudo raspi-config` → Interface Options →
   Camera, or `camera_auto_detect=1` in `config.txt`), reboot, and
   verify with `libcamera-hello --timeout 2000` or
   `python3 checks/check_camera.py` (it SKIPs while the camera is
   disabled in config, and runs once it is enabled).
4. **Run with the camera:** `python3 pi/main.py --camera` — or set
   `COMPANION_CAMERA_ENABLED=1` in `.env`. The head then tracks the
   largest face it sees (~5 fps at 320×240), pausing while listening
   or speaking so STT/TTS get the CPU. The OLED shows the "following"
   eyes (pupils turn toward you) while tracking.
5. **USB webcam instead:** plug any UVC webcam into the USB OTG hub.
   It appears as `/dev/video0` with no driver install. Set
   `CAMERA_SOURCE = "usb"` in `pi/config.py`. A 720p webcam is fine —
   the code downscales frames to 320×240 for tracking.

What the camera adds: face-follow (head turns to look at you),
person detection, and any vision features built on it later. What it
costs: ~₹3,500 for Camera Module 3 + cable (~₹9,250 total build), or
~₹600 for a USB webcam (~₹6,600 total build) — and ~180 MB of RAM
(OpenCV + Picamera2), which is why v1 leaves it out.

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
  Pi CSI          ──► (later) Camera Module 3
  Pi USB OTG      ──► hub ──► USB mic, (webcam later)
```

## Assembly order

1. **Flash the OS.** Raspberry Pi OS Lite (64-bit) on the microSD,
   enable SSH + I2C + I2S in `raspi-config` / `config.txt` (camera
   enable comes later, only when you add a camera). Run
   `tools/install.sh` on the Pi (see below).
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
6. **Mount the head.** OLED in the front of the head box, speaker
   inside the base (facing out/down). The camera hole in the head
   front stays empty in v1 — it is there for the later camera add-on.
7. **Wire audio + button.** I2S amp, USB mic, push-to-talk button.
8. **First run.** `python3 pi/main.py` — say "hey chitty, what time is
   it", hear it answer, watch the eyes react.
9. **Face-follow check (later, once a camera is fitted).** Run
   `python3 pi/camera_follow.py --test` — move your face side to side
   and watch the head track you. The OLED shows the "following" eyes
   (pupils turn toward you) while tracking. See "Adding the camera
   later" above.

## Software

```
pi/
  main.py          state machine: wake -> listen -> think -> speak (+ face + head)
                   default = lite (voice-only, no camera);
                   --camera = enable face-follow, --preflight = startup checks
  preflight.py     startup checks: Python/disk/RAM/models/I2C/camera/mic/LLM key
  brain.py         LLM brain (cloud / local / rule fallback) + conversation history
  face.py          OLED face renderer (hardware-independent core + SSD1306 driver)
  servos.py        pan-tilt driver (gpiozero hardware PWM, mock fallback)
  speech.py        wake-word (Vosk spotting), Vosk/Whisper STT, Piper/espeak TTS
  camera_follow.py face-follow (later add-on, off in v1): Picamera2 /
                   USB webcam capture, Haar face detection, pan-tilt
                   tracking — enable with --camera
  config.py        all tunables in one place (incl. LLM mode, key env var)
tools/
  install.sh       Pi setup: apt packages (incl. libgl1 for OpenCV), Python
                   deps, I2C/I2S/camera enable, Vosk + Piper downloads,
                   first-boot checklist. Fails fast on <2 GB free disk.
  render_face.py   render face expressions to PNGs (no hardware needed)
tests/
  test_brain.py    LLM brain: history/follow-ups, fallback chain (mocked HTTP)
  test_face.py     face renderer -> PNG files (runs anywhere)
  test_servos.py   servo commands against a mock (runs anywhere)
  test_checks.py   per-module check scripts in --mock mode (no hardware)
checks/
  check_*.py       one standalone check per module — see checks/README.md
                   (run `python3 checks/check_all.py [--mock]` on the Pi)
  check_all.py     runs every module check, prints a PASS/FAIL summary
  check_smooth.py  smoothness report: per-stage latency, RAM, fps vs budget
docs/
  esp32-v2-note.md sketch of a future ESP32-S3 split (not used in v1)
```

Run on the Pi: `python3 pi/main.py`
Run tests anywhere: `python3 -m pytest tests/ -v` (or `bash tests/run_tests.sh`)

## Will it run smoothly? (Pi Zero 2 W — measured / estimated)

Run `python3 checks/check_smooth.py` on the Pi for the live report
(`--mock` on a host gives estimates, labelled as such).

### Expected performance — v1 lite mode (default, camera off)

| Stage | Expected |
|---|---|
| Wake word ("hey chitty") | 0.2–0.5 s to trigger (Vosk model loaded once at start) |
| STT (Vosk, streaming) | speech + 2 s silence — **not** a fixed 8 s any more |
| LLM round-trip (Groq, cloud) | ~0.5–1 s (fastest free tier) |
| TTS (Piper) | ~1 s for a short reply (max 220 tokens) |
| **Total: end of speech → spoken reply** | **2–4 s** (budget 6 s) |
| Face (OLED) | 6 fps, ~0.3 ms/frame render |
| Face-follow | Off (camera + OpenCV not loaded) |
| RAM | **~120 MB total** — no OpenCV, no Picamera2 |

### Expected performance — camera mode (`python3 pi/main.py --camera`)

| Stage | Expected on the Zero 2 W |
|---|---|
| Wake word ("hey chitty") | 0.2–0.5 s to trigger (Vosk model loaded once at start) |
| STT (Vosk, streaming) | speech + 2 s silence — **not** a fixed 8 s any more |
| LLM round-trip (Groq, cloud) | ~0.5–1 s |
| TTS (Piper) | ~1 s for a short reply (max 220 tokens) |
| **Total: end of speech → spoken reply** | **2–5 s** (budget 6 s) |
| Face (OLED) | 6 fps in lite mode (10 fps with `COMPANION_LITE_MODE=0`), ~0.3 ms/frame render |
| Face-follow | ~5 fps, Haar on a 160-wide downscale every 3rd frame; pauses during listen/speak |
| RAM | **~300 MB total** — Python ~25 MB, Vosk ~50 MB, OpenCV ~120–180 MB, Picamera2 ~40 MB, Piper ~30 MB. Leaves ~200 MB headroom on 512 MB. |

### What was optimised in the smoothness pass

1. **Vosk model cached** — it used to be reloaded (~50 MB, ~1–2 s)
   on *every* wake-word wait and *every* utterance. Now loaded once
   and reused for the whole run.
2. **Streaming STT** — it used to record a fixed 8 s, then transcribe.
   Now it feeds audio to Vosk live and stops 2 s after you stop
   talking. A 2 s question now takes ~4 s to hear, not 8 s.
3. **Frame-skipping face-follow** — Haar detection every 3rd frame on
   a 160-wide downscale (~25–50 ms) instead of every frame at 320×240
   (~100–200 ms); the last face rect is reused in between.
4. **History capped at 6 turns** (was 8) — smaller LLM payloads.
5. **Whisper refused by default** — torch needs ~300+ MB RAM; it only
   runs with `COMPANION_ALLOW_WHISPER=1`, otherwise Vosk is used.
6. **OpenCV never loads in lite mode** — the biggest RAM hog
   (~120–180 MB) simply isn't imported.
7. **Watchdog + graceful degradation** — a crashed face-follow thread
   restarts up to 3 times, then the robot goes voice-only; a dead
   OLED / servo / mic / camera logs a clear error and the robot keeps
   talking instead of exiting. 5 failed turns in a row stops the loop
   with a "check the mic" message.
8. **Preflight** — `python3 pi/main.py --preflight` (or
   `pi/preflight.py`) checks Python, disk, RAM, models, I2C, camera,
   mic tools and the LLM key *before* the main loop, and tells you
   what's degraded instead of crashing halfway.

### If it lags, turn things off in this order

1. The v1 default is already lite (no camera, 6 fps face) — the
   biggest single win (~180 MB saved vs camera mode). If you added a
   camera, drop back to `python3 pi/main.py` without `--camera`.
2. `COMPANION_FOLLOW_DETECT_EVERY=5` — even less detection work.
3. Check power first: `python3 checks/check_power.py` — an
   under-voltage supply (thin USB cable, weak charger) throttles the
   CPU and looks exactly like "slow software". Use the official 5V 3A
   supply.
4. If the network is slow, the LLM round-trip dominates — the rules
   fallback answers instantly, or run a local LLM on a PC (`local` mode).

### What still cannot be verified without the Pi

All host numbers above are estimates (the smooth check multiplies host
timings by x8). Real values still to measure on hardware: Vosk model
load time, actual Haar fps at 320×240, Piper TTS time for a real
reply, `vcgencmd get_throttled` under servo+speaker load, and the
true end-to-end latency in a real room. Run
`python3 checks/check_smooth.py` (no `--mock`) on the Pi and compare
with this table.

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
- **Latency:** expect **2–4 s** from end of speech to spoken reply in
  cloud mode (STT: speech + 2 s silence, Groq round-trip ~0.5–1 s,
  Piper ~1 s). STT is streaming now — it used to record a fixed 8 s per
  turn. Whisper tiny is more accurate than Vosk but too slow here
  (~10 s+ per utterance) and is refused by default (torch needs
  ~300 MB RAM); Vosk `small-en-in` is the default. Piper TTS is fast
  enough; the `espeak` fallback sounds robotic.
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
- **No camera in v1:** the robot cannot see you yet — no face-follow,
  no person detection, no vision. It still nods, shakes and turns its
  head toward sound. The camera is a later plug-in add-on (see
  "Adding the camera later"); the head already has the hole for it.
- **Face-follow limits (once a camera is added):** tracking runs at
  ~5 fps on 320×240 frames — smooth enough for a head, not for fast
  motion. It pauses while the robot is listening or speaking so STT/TTS
  get the CPU, then resumes. The Haar cascade finds frontal faces
  well; it struggles with faces in profile, in low light, or partly
  covered. It follows the *largest* face, so in a group it picks the
  closest person.
- **Hearing:** a cheap USB mic in a noisy room will mis-hear. Keep the
  robot close and speak clearly; a mic array is a v2 upgrade.

## License / credit

Starter project built for personal use. Vosk, Piper, OpenCV, gpiozero
and luma.oled are their authors' work under their own licences — see
`requirements.txt` for links.
