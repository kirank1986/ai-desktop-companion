# Shopping list — Chitty, compact desktop companion robot (exhaustive)

**Robot:** Chitty — Pi Zero 2 W, real voice AI ("Hey Chitty"), SSD1306 OLED
face, pan-tilt head. **v1 has NO camera** — voice, face and servos only;
the camera (Pi Camera Module 3 or USB webcam) is a later add-on, §5.
**Repo:** `kirank1986/ai-desktop-companion` · **Project folder:**
`desktop-companion-robot-compact/`

**How this list was built:** every source was checked — `README.md` parts
list, `pi/config.py` (pins, I2C/I2S/PWM, camera, mic, speaker), `pi/*.py`,
`checks/*.py` + `checks/README.md`, `tools/install.sh` (system libs,
models), `requirements.txt`, and `pcb/README.md` + `pcb/BOM.csv`
(every PCB component, header, terminal, fuse, diode, cap, resistor,
LED and button). Nothing in those files is left out of this list.

**Prices are Indian online estimates, Dec 2026, incl. GST where sellers
list it. They are budgeting estimates, not quotes — check the seller
page before paying. Where two sources in this project disagree, the
range below shows both and §10 explains the correction.**

**Priority:** `Must` = robot does not work without it · `Optional` = nice
to have, robot works without it · `Spare` = buy now so a broken part
does not stop the build.

**Order in this order:** (1) Pi Zero 2 W first — it goes out of stock
fastest; (2) small parts in one Robu/Evelta cart; (3) HAT PCB **last,
and only after the final Gerbers are in `pcb/`** — the PCB in the repo
now is a draft, not ERC/DRC-checked (see §7). **Do NOT order the
camera now** — §5 is a later add-on, not part of the v1 build.

---

## 1. Core — the brain

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 1.1 | **Raspberry Pi Zero 2 W, WH version (pre-soldered 40-pin GPIO header)** — quad-core Cortex-A53 1 GHz, 512 MB RAM, Wi-Fi + Bluetooth, micro-USB power + micro-USB OTG, CSI camera port | 1 | Must | 1,750–2,300 | Robu / Evelta / element14 / Fab.to.Lab / Botbit — see stock warning below |
| 1.2 | **microSD card 32 GB, Class 10 / A1** (SanDisk Ultra or equivalent) — OS + Vosk model (~40 MB) + Piper voice (~60 MB); install.sh needs ≥2 GB free | 1 | Must | 350–450 | Robu / Amazon India |
| 1.3 | **Spare microSD card 32 GB, Class 10 / A1** — same spec as 1.2 | 1 | Spare | 350–450 | Same as 1.2 |

**⚠️ Stock warning — Pi Zero 2 W:** often out of stock at Robu and
Evelta (both showed Out of Stock in a Dec 2026 check; Evelta listed
₹1,748.76 incl. GST). Botbit listed ₹1,699 + 18% GST in stock at the
same check. Do **not** pay ₹5,000+ for a Zero 2 W — that is a
reseller markup. **Buy the WH version only.** A plain (bare) Zero 2 W
(~₹1,900) needs its GPIO header soldered on, and this build is
**wiring-only, no soldering** — the bare board is the wrong buy.

## 2. Face — OLED display

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 2.1 | **SSD1306 OLED display, 128×64, 0.96", I2C** — 4-pin module with header already fitted, I2C address 0x3C (some modules are 0x3D — set `OLED_I2C_ADDRESS` in `pi/config.py` if yours is). VCC = 3V3 only, never 5V | 1 | Must | 250–400 | Robu / Evelta / Amazon India |
| 2.2 | Spare SSD1306 OLED, same spec as 2.1 | 1 | Spare | 250–400 | Same as 2.1 |
| 2.3 | (Optional) SSD1306/SH1106 OLED 1.3" — drop-in upgrade, needs a one-line driver change | 1 | Optional | ~350 | Robu / Amazon India |

Wiring (from `pi/config.py` / README): VCC→3V3 (pin 1), GND→GND (pin 6),
SCL→GPIO 3 (pin 5), SDA→GPIO 2 (pin 3).

## 3. Head — servos + bracket

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 3.1 | **SG90 micro servo, 9 g** — 180° travel, 3-pin female plug already fitted (orange = signal, red = 5V, brown = GND). Pan: GPIO 12 (HW PWM0). Tilt: GPIO 13 (HW PWM1) | 2 | Must | 300 (₹150 each) | Robu / Amazon India |
| 3.2 | **Pan-tilt bracket kit for SG90** (2-axis, acrylic) — or 3D-print the bracket | 1 | Must | 250 | Robu / Amazon India / local 3D print |
| 3.3 | Spare SG90 micro servo, same spec as 3.1 | 1 | Spare | 150 | Same as 3.1 |
| 3.4 | Servo extension cables (3-pin, ~15–30 cm) — only if the servo leads do not reach the Pi/HAT | 2 | Optional | ~100 | Robu / Amazon India |

Software clamps travel to ±60° pan / ±30° tilt (`PAN_LIMIT_DEG` /
`TILT_LIMIT_DEG` in `pi/config.py`). **Servo power rule:** servos run
from the external 5 V rail, **never** from the Pi's 5 V GPIO pin.
On the HAT, JP1 must be on 1–2 (servo from USB-C).

## 4. Voice — ears and mouth

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 4.1 | **USB microphone, mini USB mic** — any USB mic that appears in `arecord -l`. A cheap mini USB mic works; a mic array is a v2 upgrade | 1 | Must | 350–800 | Robu / Amazon India |
| 4.2 | **MAX98357A I2S amp module (ready-made board, header pins fitted) — NOT the bare IC** — BCLK→GPIO 18, LRCLK→GPIO 19, DIN→GPIO 21, SD→GPIO 26, VIN→5V, GND→GND | 1 | Must | ~250–350 | Robu / Amazon India |
| 4.3 | **Speaker, 3 W, 4 Ω, 28 mm diameter mini** — wires to the MAX98357 module's OUT+/OUT− screw terminal. **28 mm, not 40 mm** — a 40 mm speaker does not fit the 34 mm-tall housing base (see `housing/README.md` fit risk #4) | 1 | Must | ~150–250 | Robu / Amazon India |
| 4.4 | Short speaker wire (red/black, ~10 cm) — from amp module OUT+/OUT− to the HAT speaker terminal J8, if using the HAT (see §7 note: J8 is a breakout, not traced to J7) | 1 set | Must if using HAT | ~30 | Robu / local |
| 4.5 | (Optional) USB speaker, cheap — alternative to 4.2 + 4.3, not in addition | 1 | Optional (alternative) | ~300 | Amazon India |
| 4.6 | (Optional) I2S MEMS microphone — alternative to the USB mic 4.1, more wiring, not in addition | 1 | Optional (alternative) | ~250 | Robu |

## 5. Vision — camera (LATER / optional, NOT for v1)

**Do not buy these for the v1 build.** The v1 robot starts without a
camera — voice AI, OLED face and pan-tilt head only. The camera is a
plug-in add-on for later: the code (`pi/camera_follow.py`, `--camera`
flag), the camera check and the housing (Ø10 camera hole in
`head_front`) already support it, so no rebuild is needed. When you
are ready, buy 5.1 + 5.2 together (or 5.3 instead) and follow README
"Adding the camera later".

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 5.1 | **Raspberry Pi Camera Module 3, standard** — 12 MP, Sony IMX708, autofocus, CSI | 1 | **Later (optional)** | 3,000–3,300 | Robu / Robocraze / Evelta — see correction §10 |
| 5.2 | **⚠️ Pi Zero CSI camera cable / adapter — EASY TO MISS** — the Camera Module 3 ships with a 15-pin cable for full-size Pi boards. **The Pi Zero 2 W needs the smaller Zero CSI cable** (15-pin to 22-pin / Zero camera cable, **30 cm** — buy the long one, not the short one that ships with the camera; the housing needs the slack loop for ±60° pan, see `housing/README.md`). Without it the camera cannot plug into the Zero at all | 1 | **Later (optional)** | 150–250 | Robu / Evelta (listed on the Camera Module 3 page — "Buy Now" link) |
| 5.3 | (Optional) UVC USB webcam, 720p — fallback instead of 5.1, not in addition; bulkier, needs a bigger head cut-out; set `CAMERA_SOURCE = "usb"` in `pi/config.py` | 1 | **Later (alternative)** | 600–1,500 | Amazon India / Robu |

**⚠️ Stock warning — Camera Module 3:** also goes out of stock.
Robu listed ₹3,299 in stock in a Dec 2026 check. See §10 — the
₹1,100 price in the project's README is wrong for this module.

## 6. Power + cables — read the port note first

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 6.1 | **Power supply, 5 V / 3 A, 5.1 V preferred** — official Raspberry Pi supply preferred. With the HAT, use **5.1–5.2 V**: the HAT's Schottky diode D1 drops ~0.4 V, so a 5.0 V supply can leave the Pi at ~4.5 V, below its 4.75 V minimum (see `pcb/README.md`) | 1 | Must | 350–750 | Robu / Amazon India |
| 6.2 | **USB-C cable, 5 V / 3 A rated, good quality, short** — **for the HAT power input (J2) only.** Thin cables drop voltage and look exactly like "slow software" | 1 | Must if using HAT | 150–250 | Amazon India / Robu |
| 6.3 | **Micro-USB cable, 5 V / 3 A rated** — **for powering the Pi Zero 2 W directly, without the HAT.** ⚠️ Correction: the Pi Zero 2 W's power port is **micro-USB, not USB-C** (see §10). The README's "Pi USB-C power port" is wrong. Buy 6.2 **or** 6.3 depending on your route — you need one power cable, not both, unless you want a spare | 1 | Must if NOT using HAT | 150–250 | Amazon India / Robu |
| 6.4 | **Micro-USB OTG adapter + USB hub** — the Pi Zero has one micro-USB OTG port; the USB mic (and USB webcam, if used) plug in through this | 1 | Must | 250 | Robu / Amazon India |
| 6.5 | Spare power supply, same spec as 6.1 (a weak supply is the #1 cause of under-voltage reboots — `checks/check_power.py` will tell you) | 1 | Spare | 350–750 | Same as 6.1 |

Power budget (from `pcb/README.md`): typical ~1.5 A, worst case ~2.7 A
(both servos stalled + loud speaker + Pi at load). 5 V / 3 A is the
right size.

## 7. HAT PCB — Companion Robot HAT (optional, tidy build only)

**You do NOT need the HAT.** The breadboard/Dupont wiring in the
README works exactly the same and is the recommended build. Order
the HAT only if you want a tidy board later — and **only after the
final Gerbers are in `pcb/`**. The PCB in the repo now is a draft:
**KiCad ERC/DRC have NOT been run, no Gerbers exist yet**, and a
separate KiCad finalisation is in progress. Do not order from the
draft files.

If/when you do order it, this is the **complete** PCB BOM, cross-checked
against `pcb/BOM.csv` (every line is in this list — nothing omitted):

| Ref | Item — exact spec | Qty | Est. ₹ |
|---|---|---|---|
| J1 | 40-pin female header, 2×20, 2.54 mm, stackable / long-pin, for Pi Zero pHAT | 1 | 40 |
| J2 | USB-C receptacle, 16-pin, mid-mount (GCT USB4085 or generic — **verify footprint against the part you buy**; footprints vary) | 1 | 120 |
| F1 | Polyfuse MF-R250, 2.5 A hold / 5 A trip, 1812 SMD (Bourns MF-R250) | 1 | 25 |
| D1 | Schottky diode SS34, 3 A 40 V, SMA — reverse-polarity (~0.4 V drop, see §6.1) | 1 | 8 |
| D2 | TVS diode SMAJ5.0A — **DNP (do not fit unless wanted)**, optional ESD/surge, bottom side | 1 | 10 |
| J3 | Screw terminal, 2-pin, 5.08 mm — optional external 5 V servo supply in | 1 | 25 |
| JP1 | Jumper header 1×3 + shunt — servo source select (1–2 = USB-C, normal; 2–3 = Pi 5 V, bench only) | 1 | 15 |
| J4 | Pin header 1×3, 2.54 mm — pan servo | 1 | 5 |
| J5 | Pin header 1×3, 2.54 mm — tilt servo | 1 | 5 |
| C1 | Electrolytic capacitor 470 µF, 6.3 V, radial — servo bulk cap | 1 | 15 |
| C2 | Ceramic capacitor 100 nF, 0805 — pan decoupling | 1 | 2 |
| C3 | Ceramic capacitor 100 nF, 0805 — tilt decoupling | 1 | 2 |
| C4 | Electrolytic capacitor 100 µF, 6.3 V, radial — 5 V bulk cap | 1 | 10 |
| J6 | Pin header 1×4, 2.54 mm — OLED SSD1306 | 1 | 5 |
| R1 | Resistor 4.7 kΩ, 0805 — **DNP (do not fit)**; Pi already has 1.8 kΩ I2C pull-ups | 1 | 1 |
| R2 | Resistor 4.7 kΩ, 0805 — **DNP (do not fit)** | 1 | 1 |
| J7 | Pin header 1×6, 2.54 mm — MAX98357A module | 1 | 8 |
| J8 | Screw terminal, 2-pin, 5.08 mm — speaker out (breakout, see note below) | 1 | 25 |
| SW1 | Tactile switch, 6×6 mm, through-hole — push-to-talk (GPIO 17 → GND) | 1 | 10 |
| R3 | Resistor 10 kΩ, 0805 — button pull-up | 1 | 1 |
| C5 | Ceramic capacitor 100 nF, 0805 — button debounce | 1 | 2 |
| LED1 | LED, green, 0805 — power | 1 | 3 |
| R4 | Resistor 1 kΩ, 0805 — power LED | 1 | 1 |
| LED2 | LED, blue, 0805 — listening | 1 | 3 |
| R5 | Resistor 330 Ω, 0805 — listening LED | 1 | 1 |
| R6 | Resistor 10 kΩ, 0805 — amp SD pull-up | 1 | 1 |
| J9 | Pin header 1×10, 2.54 mm — spare GPIO | 1 | 10 |
| J10 | Pin header 1×4, 2.54 mm — I2C expansion | 1 | 5 |
| R7 | Resistor 5.1 kΩ, 0805 — USB-C CC1 pull-down | 1 | 1 |
| R8 | Resistor 5.1 kΩ, 0805 — USB-C CC2 pull-down | 1 | 1 |
| PCB | **2-layer PCB, 65×30 mm, 1.6 mm, 1 oz copper, HASL/ENIG, green mask, white silkscreen** — 5 pcs from JLCPCB/PCBWay/LionCircuits | 5-pack | 350–600 |
| — | **HAT parts subtotal (excl. PCB)** | — | **₹361** |
| — | **Per HAT (parts ₹361 + one PCB from a 5-pack, ₹70–120)** | — | **₹431–481** |

**Where to order the HAT:** JLCPCB (cheapest, ~₹350–600 for 5 + shipping,
5–7 days) / PCBWay / LionCircuits (India, no customs hassle, a bit
pricier). **Order it assembled** — the HAT has SMD parts (0805
resistors/caps/LEDs, polyfuse, SS34) that need soldering, and this
build is wiring-only. JLCPCB assembly is the way to get it
ready-made; check the assembly fee at order time (not included in
the ₹431–481 above).

**HAT notes (from `pcb/README.md`, do not skip):**
- J8 (speaker terminal) is a **breakout, not traced to J7** in this
  revision — run short wires from the amp module's OUT+/OUT− to J8
  (item 4.4 above). v1.1 would put the amp IC on-board.
- D2 is on the bottom side and DNP; R1/R2 are DNP — do not fit them.
- JP1 must be on **1–2** before first power-on.
- Before powering on: continuity check (5V_SYS→GND open,
  5V_SERVO→GND open, 3V3→GND open), D1 orientation (band faces the
  Pi / 5V_PI side), then one peripheral at a time (OLED → one servo
  → amp → second servo). Full checklist in `pcb/README.md`.

## 8. Wiring, mounting, body — wiring only, no soldering

| # | Item — exact spec | Qty | Priority | Est. ₹ | Where to order |
|---|---|---|---|---|---|
| 8.1 | **Dupont jumper wires, female-to-female, 20 cm** — 1 pack (40 wires). OLED (4), amp (6), button (2), spares | 1 pack | Must | 150 | Robu / Amazon India |
| 8.2 | **Dupont jumper wires, female-to-male, 20 cm** — 1 pack, for breadboard rail / servo power rail if building without the HAT | 1 pack | Must if NOT using HAT | 150 | Robu / Amazon India |
| 8.3 | **Small solderless breadboard / power rail** — servo 5 V rail + common GND, if building without the HAT. Not needed if using the HAT | 1 | Must if NOT using HAT | 100–200 | Robu / Amazon India |
| 8.4 | **M2.5 standoffs + screws, 11 mm** — 4×, for the HAT mounting holes (3.5, 3.5) / (61.5, 3.5) / (3.5, 26.5) / (61.5, 26.5) mm; also for mounting the Pi in the base | 1 set | Must | ~100 | Robu / Amazon India |
| 8.5 | M2 / M2.5 screws + nuts, assorted — for servo bracket + head box | 1 set | Must | ~100 | Robu / Amazon India |
| 8.6 | **Push button on a breakout board** (tactile, pre-crimped leads) — **wiring-only version** of the README's "tactile button + 10 kΩ resistor". The bare 6×6 mm tactile switch in the PCB BOM is the HAT's on-board SW1, not this one — do not confuse them | 1 | Must | 80–150 | Robu / Amazon India |
| 8.7 | **Enclosure / body** — 3D-printed shell, or 9 cm round base + head box from acrylic/foam board. Head ~6 cm wide, base ~9 cm diameter, total ~10×10×10 cm, ~300–350 g assembled | 1 | Must | 300–1,000 | Local 3D-print service / Robu |
| 8.8 | Double-sided foam tape / Velcro strips — mounting OLED, speaker, Pi in the base | 1 set | Optional | ~100 | Amazon India / local |
| 8.9 | Small heatsink for Pi Zero 2 W (stick-on) — `checks/check_power.py` flags temperature >80 °C; the Zero throttles above 80 °C | 1 | Optional | 50–150 | Robu / Amazon India |
| 8.10 | Cable ties, small (10 cm) — tidy the servo/camera cables so the tilt servo does not tug the CSI ribbon | 1 pack | Optional | ~50 | Amazon India / local |
| 8.11 | **Housing fasteners (from `housing/README.md`)** — M2.5×6 mm ×4 (Pi), M2.5×10 mm ×4 (base lid), M2.5×8 mm ×12 (tilt bracket + head panels), M2×6 mm ×10 (OLED, camera, servo horns, turntable), M3×8 mm ×1 (pan-horn centre, usually included with the servo), Ø3×12 mm pin ×1 (left tilt pivot), **4× M8 steel nuts (~25 g each) as base ballast**, 2× small zip ties (tilt servo), double-sided foam tape, 4× Ø12 self-adhesive rubber feet | 1 set | Must | ~200–300 | Robu / Amazon India / local hardware |

## 9. Tools — wiring only, no soldering iron

| # | Item | Qty | Priority | Est. ₹ |
|---|---|---|---|---|
| 9.1 | Small Phillips screwdriver (PH0/PH1) — screw terminals, bracket, standoffs | 1 | Must | ~150 (or a set you own) |
| 9.2 | Small flat screwdriver — HAT screw terminals J3/J8, amp module speaker terminal | 1 | Must | ~100 |
| 9.3 | Tweezers (fine) — CSI ribbon locking tab, Dupont wires in tight spaces | 1 | Must | ~100 |
| 9.4 | microSD card reader / adapter (USB) — flash Raspberry Pi OS from a laptop/PC, if your laptop has no SD slot | 1 | Must if no SD slot | 150–300 |
| 9.5 | Multimeter (basic) — the HAT pre-power checklist needs continuity + voltage checks (5V_SYS→GND open, 5V_PI 4.9–5.2 V). Borrow one if you do not own one | 1 | Must if using HAT | ~500 (or borrow) |
| 9.6 | Laptop/PC with internet + Wi-Fi network — flashing the OS, downloading models, setting the LLM key | — | Must | (already have) |
| 9.7 | **No soldering iron, no solder, no flux** — this build is wiring-only. The only exception is the HAT PCB itself: order it **assembled** (see §7), do not solder it yourself | — | — | ₹0 |

## 10. Software, models, accounts — free, no hardware to order

Nothing here costs money at the free tier. **Never put a real API key
in this repo or in this file** — keys go in `.env` on the Pi only
(`.env` is gitignored; see `.env.example`).

| # | Item | What it is | Cost | Where / how |
|---|---|---|---|---|
| 10.1 | Raspberry Pi OS Lite (64-bit) | Pi operating system — flash to the microSD with Raspberry Pi Imager | Free | raspberrypi.com software page / Raspberry Pi Imager |
| 10.2 | Vosk model `vosk-model-small-en-in-0.4` (~40 MB) | Offline speech-to-text, downloaded by `tools/install.sh` from alphacephei.com/vosk/models/ | Free | Auto-downloaded by `tools/install.sh` |
| 10.3 | Piper voice `en_US-lessac-medium.onnx` + `.onnx.json` (~60 MB) | Offline text-to-speech, downloaded by `tools/install.sh` from Hugging Face `rhasspy/piper-voices` | Free | Auto-downloaded by `tools/install.sh`; Piper binary from github.com/rhasspy/piper/releases, or use the espeak fallback (`COMPANION_TTS_ENGINE=espeak`) |
| 10.4 | espeak-ng | TTS fallback (robotic, but works if Piper is missing); installed by `tools/install.sh` via apt | Free | apt (`espeak-ng`) |
| 10.5 | OpenCV + Picamera2 + `python3-opencv` | Face-follow (Haar cascade ships with OpenCV — no separate download) + Pi Camera; installed by `tools/install.sh` via apt | Free | apt on the Pi |
| 10.6 | Python packages in `requirements.txt` | Pillow, luma.oled (SSD1306 driver), gpiozero (servos/button), vosk, sounddevice, numpy, pytest | Free | `pip install -r requirements.txt` (via `tools/install.sh`) |
| 10.7 | **LLM API key — free tier (Groq, the default)** | The smart brain. Groq free tier, fastest (~0.5 s/turn), model `llama-3.3-70b-versatile`. Set `COMPANION_LLM_API_KEY` in `.env`; pick model/endpoint in `pi/config.py` | Free tier / ~₹0 | Groq console — get a free key there |
| 10.8 | LLM API key — free-tier fallback (Gemini) | Google Gemini free tier via Google AI Studio — used only if the Groq call fails. Set `COMPANION_LLM_FALLBACK_API_KEY` in `.env`; leave empty to skip the fallback step | Free tier / ~₹0 | Google AI Studio (Gemini) — get a free key there |
| 10.9 | LLM API key — free-tier alternatives | OpenRouter (free models) — same OpenAI-compatible format, same `.env` key, just change `COMPANION_LLM_BASE_URL` / `COMPANION_LLM_MODEL` | Free tier / ~₹0 | OpenRouter |
| 10.10 | (Optional, paid) OpenAI `gpt-4o-mini` | Only if you outgrow the free tiers: ~₹0.05–0.30 per turn, ~₹50–150/month casual use | Paid, optional | OpenAI platform |
| 10.11 | (Optional) Local LLM — `llama.cpp` server on a PC / Pi 5 / Jetson on your LAN | Fully offline smart brain; **not** a Pi Zero workload (needs 1–3 GB RAM just to load a 1–3 B model) | Free (own hardware) | Set `LLM_MODE=local`, `COMPANION_LLM_LOCAL_BASE_URL` |

If no key is set, the robot still works — it answers from the
rule-based fallback and tells you the LLM is offline.

## 11. Optional upgrades (not v1 — do not order now)

| Item | Why later | Est. ₹ |
|---|---|---|
| USB mic array (e.g. ReSpeaker 4-mic) | Better hearing in a noisy room; v2 | ~1,500–2,500 |
| SSD1306 1.3" OLED | Bigger face, same driver | ~350 |
| Raspberry Pi 5 (8 GB) | Fully offline smart LLM via `llama.cpp` (local mode) | ~5,000–7,000 |
| ESP32-S3 | Always-on wake-word while the Pi sleeps (see `docs/esp32-v2-note.md`) | ~500–800 |
| Battery pack (Li-ion + BMS) | Portable robot, untethered from the wall | ~1,000+ |
| 3D-printed polished shell | Make it pretty after it works | ~500–1,000 |

---

## Totals

| Build | Must-have total (₹) |
|---|---|
| **A. v1 breadboard build (recommended first build, no HAT, NO camera)** — §1–§4 + §6 + §8 items 8.1–8.7 | **~₹5,900** (range ₹5,600–6,300 — see note) |
| **B. v1 + USB webcam later** (5.3 instead of nothing) | **~₹6,600** (range ₹6,200–7,500) |
| **C. v1 + Camera Module 3 + Zero CSI cable later** (5.1 + 5.2) | **~₹9,250** (range ₹8,500–10,000 — see note) |
| **D. HAT build** — C + one assembled HAT (§7, ₹431–481 + assembly fee) + USB-C cable 6.2, minus breadboard rail 8.3 | **~₹9,700 + assembly fee** |
| Spares (§1.3, §2.2, §3.3, §6.5) | **+~₹1,100–1,500** if bought now |
| Tools (§9, if buying new) | **+~₹500–1,100** (multimeter is the big one; borrow it if you can) |
| LLM running cost | **₹0 on Groq/Gemini free tiers**; ~₹50–150/month if paid |

**How total A is reached (v1, must-have, mid-range):** Pi Zero 2 W WH
₹2,300 + microSD ₹400 + OLED ₹300 + servos ₹300 + bracket ₹250 +
USB mic ₹500 + MAX98357 + speaker ₹400 + button breakout ₹100 +
power supply ₹450 + OTG adapter/hub ₹250 + Dupont wires ₹300 +
breadboard rail ₹150 + standoffs/screws ₹200 + enclosure ₹500 +
micro-USB cable ₹200 = **₹5,600–5,900**. The range allows for seller
price differences. **Total C is A + Camera Module 3 ₹3,299 + Zero CSI
cable ₹200 ≈ ₹9,250**; **total B is A + USB webcam ~₹600–1,500 ≈
₹6,600**.

---

## 12. Corrections — what earlier lists missed or got wrong

These were found by cross-checking this list against every source
file. Earlier totals in this project (~₹5,480–₹6,380) are
**underestimates** — they used the wrong camera price and missed the
items below.

1. **Camera Module 3 price — README used to say ₹1,100, real price is
   ₹3,000–3,300.** Robu listed ₹3,299 (in stock, Dec 2026 check);
   other trackers show ₹3,158. ₹1,100 is closer to a Camera Module 2
   price. The README now lists the real price, and the camera is a
   later add-on (§5), not part of the v1 total. **This list
   uses ₹3,299.**
2. **Pi Zero CSI camera cable — missing from every earlier parts
   list.** The Camera Module 3 ships with a 15-pin cable for
   full-size Pi boards; the Pi Zero needs its own smaller CSI cable
   (§5.2, ₹150–250). Without it the camera cannot connect at all.
3. **Pi Zero power port is micro-USB, not USB-C.** The README says
   "5V 3A USB-C" and "Pi USB-C power port" — wrong for the Pi itself.
   USB-C is correct only for the **HAT's** power input (J2). Without
   the HAT you need a **micro-USB** power cable (§6.3). This list
   lists both and says which route each belongs to.
4. **PCB BOM total in `pcb/BOM.csv` says ₹711 — misleading.**
   The parts sum to ₹361 (verified by adding all 30 lines); ₹711 =
   ₹361 parts + ₹350 for a **5-pack** of PCBs counted as one board.
   Per HAT the real cost is **₹361 + ₹70–120 (one PCB from a
   5-pack) = ₹431–481**, plus the assembly fee if ordered assembled.
   This list uses ₹431–481.
5. **USB mic price — README said ₹350, earlier chat said
   ₹800–1,500.** A basic mini USB mic is ₹350–500; a better mic is
   ₹800+. This list uses a range, ₹350–800.
6. **Pi Zero 2 W price — README said ₹2,300 (WH), earlier chat said
   ₹1,500–1,900.** The WH (pre-soldered header) version is the one
   to buy and costs more than the bare board; Evelta listed
   ₹1,748.76 incl. GST for the board. This list uses ₹1,750–2,300
   and stresses WH-only.
7. **Push button — two different parts.** The README parts list
   ("tactile button + 10 kΩ resistor", ₹30) and the PCB BOM (SW1,
   bare 6×6 mm tactile switch, ₹10) are **not the same item**: SW1
   is the HAT's on-board button; the wiring-only build needs a
   **button on a breakout board with pre-crimped leads** (§8.6,
   ₹80–150). Both are now listed separately.
8. **Heatsink — mentioned only in `checks/README.md`** (temperature
   >80 °C → throttle) but in no parts list. Added as optional §8.9.
9. **Spare parts — in no earlier list.** Spare microSD (§1.3),
   spare OLED (§2.2), spare SG90 (§3.3) and spare power supply
   (§6.5) added — a dead SD card or servo is the commonest reason
   a build stalls for a week waiting on delivery.
10. **Speaker wire for the HAT — missing.** J8 is a breakout, not
    traced to J7, so short OUT+/OUT− wires are needed (§4.4).
11. **MicroSD card reader — missing.** Needed to flash the OS if
    your laptop has no SD slot (§9.4).
12. **Multimeter — missing.** The HAT pre-power checklist in
    `pcb/README.md` requires continuity/voltage checks (§9.5).
13. **Servo extension cables + breadboard rail + female-to-male
    Dupont wires — missing from earlier lists** for the no-HAT
    build (§8.2, §8.3, §3.4).
14. **M2.5 standoffs/screws were lumped into "jumper wires, standoffs,
    screws ₹200"** in the README — now listed separately with the
    HAT mounting-hole positions (§8.4, §8.5).
15. **PCB status — the earlier chat quoted the HAT at "~₹431" as if
    final.** It is not final: ERC/DRC have not been run, no Gerbers
    exist, the USB-C footprint is unverified, and the Schottky drop
    needs a 5.1–5.2 V supply. Do not order the PCB from the draft
    files (see §7).

**Cross-check result:** every line of `pcb/BOM.csv` (30 components +
PCB) appears in §7 above; every pin/peripheral in `pi/config.py`
(OLED I2C, servos GPIO 12/13, button GPIO 17, amp I2S GPIO 18/19/21
+ SD GPIO 26, camera CSI, USB mic) appears in §2–§5; every download
in `tools/install.sh` (Vosk model, Piper voice, apt libs) appears in
§10. No PCB part is missing from this shopping list, and no item in
this list is missing from the code/BOM it came from — except the
corrections 1–15 above, which are the discrepancies themselves.

---

*Last checked against the project files on 21 Dec 2026. Prices and
stock change — re-check the seller page for the Pi Zero 2 W and the
Camera Module 3 first, before ordering anything else.*
