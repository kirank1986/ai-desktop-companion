# Chitty on ESP32-S3 — Redesign

Date: 2026-12-28. Decision confirmed by Kiran: redesign Chitty for the
ESP32-S3 DevKitC-1 N16R8 instead of the Raspberry Pi Zero 2 W.

Source of truth for the Pi version: `~/memory/topics/chitty.md`.
Source of truth for the speaker base this redesign builds on:
`firmware/` in this repo (adapted from the build-verified ESP32 smart-speaker project: wake-word-only, "Hey Chitti", no push button, no PTT — verified ESP-IDF v5.4 build 2026-12-28; the firmware code itself is not in this repo yet, see CODE-PLAN.md). Hardware status: `~/memory/topics/esp32.md`.

Nothing in this redesign is pushed to GitHub, nothing is ordered,
and no price is invented — unknowns are marked unknown.

## 1. What stays the same

| Chitty v1 (Pi) | Chitty on ESP32-S3 |
| --- | --- |
| Compact desk robot, ~10 × 10 × 10 cm, no wheels | Same |
| Head pan/tilt, 2 × SG90 servos (servo 1 pan left/right, servo 2 tilt up/down, servo 3 spare) | Same — servos now driven by ESP32-S3 LEDC PWM, not Pi GPIO PWM |
| OLED face on the head, 0.96" SSD1306 128×64 I2C | Same display, same I2C — now driven by ESP-IDF code, not Python |
| "Hey Chitty" wake word, real voice AI (not pre-recorded replies) | Same goal, same pipeline shape |
| Breadboard first; HAT PCB only after breadboard works | Same principle — **no new PCB is designed in this redesign**; the Pi HAT Gerbers do NOT fit the ESP32 board and are not reused |
| v1 without camera; camera later | Same — no camera in v1 |
| Wiring only, no soldering | Same — modules have soldered headers; servos plug in |
| 3D-printed PLA housing later, only after breadboard works | Same — housing dimensions unchanged (100 × 100 × 109 mm, head 64 × 44 × 56 mm); the Pi mounting holes inside it do not apply to the ESP32 board, so the base interior needs a new mount plate when printing time comes (not designed here) |

## 2. What changes — honest trade-offs

### Gains

- **Board already in hand.** ESP32-S3 DevKitC-1 N16R8 was delivered
  25 Dec 2026 (Evelta #222646, ₹1,097.40 COD, settled). No more
  hunting for a Pi Zero 2 W WH — Robu out of stock, Iotcart
  backorder-only at ₹2,622.97, Evelta lists no WH board (last check
  28 Dec morning). The Pi Zero watch can stop.
- **Cheaper.** The Pi v1 breadboard build was ~₹5,900, of which
  ~₹2,700 was the Pi Zero 2 W WH alone. The ESP32 version reuses
  parts already ordered for the smart speaker (see §5); the only
  extra spend is a proper 5 V power supply (see §5).
- **Instant boot, far less power.** ESP32-S3 boots in ~1 s, idles at
  ~250–400 mA total (speaker project, measured expectation from
  README). The Pi Zero 2 W needed ~30 s to boot Linux and ~300 MB
  RAM in full mode.
- **Wake word on-chip, real-time.** ESP-SR WakeNet runs on the
  ESP32-S3 itself. On the Pi, wake-word + Vosk STT shared a
  single-core-class CPU and needed a "lite mode" to stay responsive.
- **No microSD card, no OS to corrupt.** No Linux, no SD wear, no
  `apt` updates. Power off is just power off.

### Losses — read these before building

1. **No Linux, no Python. Everything is C / ESP-IDF.**
   The Pi repo (`kirank1986/ai-desktop-companion`) is Python:
   Vosk, Piper, GPIO PWM, PIL face drawing. None of it runs on the
   ESP32-S3. The firmware is a new C project (see CODE-PLAN.md).
   Kiran's debugging changes from `ssh` + Python to
   `idf.py flash monitor` + serial logs. This is the biggest
   change in how the project is worked on.
2. **No on-device STT/TTS.** The Pi ran Vosk (offline STT) and Piper
   (offline TTS); only transcribed text went to the cloud. On the
   ESP32-S3, Whisper and Piper are far too heavy for the chip.
   STT (Groq Whisper) and TTS (OpenAI `tts-1`) are both cloud calls,
   over Wi-Fi. Consequences: Chitty needs Wi-Fi to talk at all
   (no offline mode), every spoken turn costs a Groq + OpenAI API
   call, and raw mic audio leaves the device (to Groq) — unlike
   the Pi design, where audio never left the Pi. The LLM was cloud
   on both versions (Groq, Gemini fallback on Pi; Groq only so
   far on ESP32).
3. **Wake word: a real "Hey Chitti" model now exists, but it is not
   wired into the firmware yet.** A microWakeWord model was trained
   on 2026-12-28 (5,000 steps, 63 KB, in `models/hey_chitti.tflite`
   + `models/hey_chitti.json`, cutoff 0.85) from 74 real voice clips.
   It has NOT been integrated into the firmware or tested on the
   board yet. Until integration is done, the speaker firmware still
   wakes on the placeholder **"Hi ESP"** (`wn9s_hiesp`) — saying
   "Hey Chitti" will NOT wake that build. See CODE-PLAN.md and
   `docs/esp32/wake-word-note.md`.
4. **OLED face is simpler.** The Pi drew blinking eyes, expressions
   and animations with PIL at 128×64. On the ESP32-S3 the face is
   drawn with the SSD1306 driver in C: same expressions (idle /
   listening / thinking / speaking / happy), but simpler shapes,
   no anti-aliasing, no smooth animation library. It will look
   good — it will not look like the Pi render.
5. **Camera later is harder.** On the Pi, the Camera Module 3 was a
   plug-in add-on with face-follow at ~5 fps. On the ESP32-S3,
   the DevKitC-1 has no camera connector at all. A camera later
   means a different board (ESP32-S3-EYE, or a camera module on
   SPI — slow, low fps) or a second board. Face-follow is NOT in
   scope for this redesign; treat it as a separate future decision.
6. **No timers/alarms executed locally, no local intents.** Same as
   the speaker v1: the LLM answers timer questions in words only.
   On the Pi, a local intent layer was at least possible; here it
   would have to be added as C code parsing LLM output.
7. **The Pi HAT PCB is dead.** The final KiCad HAT (ERC 0, DRC 0,
   Gerbers ready, ~₹576/HAT) is Pi-Zero-shaped and is not reused.
   Pankaj's review of it (sent 21 Dec, no reply as of 28 Dec)
   no longer blocks anything — but if Pankaj does reply, his
   comments on power/servo/I2S routing are still worth reading.
   Do NOT order the HAT.
8. **Less headroom for fancy behaviour.** 8 MB PSRAM / 16 MB flash
   sounds like a lot, but WakeNet + Wi-Fi + TLS + audio buffers
   already use most of it (speaker binary 0x114840, 64% free in
   the 3 MB app partition, 2026-12-28 build). Adding face +
   servo code is small; adding a second model or local ML is not
   free.

### What is NOT lost

- Real voice AI (wake → STT → LLM → TTS), not pre-recorded replies.
- The "Hey Chitty" name and personality — the LLM system prompt
  is where Chitty's character lives (see CODE-PLAN.md §3).
- Servo head movement, OLED face, breadboard-first discipline.
- The smart-speaker code is the starting point, not a rewrite
  from scratch: ~80% of the firmware already exists and is
  build-verified.

## 3. Architecture

```
                    ┌─────────────────────────────────┐
                    │  ESP32-S3 DevKitC-1 N16R8       │
                    │  (16 MB flash, 8 MB PSRAM)      │
                    │                                 │
  ┌──────────┐      │  ┌─────────┐   ┌──────────────┐  │
  │ INMP441  │─I2S0─▶│  │ WakeNet │   │ record (1 s  │  │
  │ mic      │      │  │ "Hi ESP"│   │ pre-roll)    │  │
  └──────────┘      │  │ (place- │   └──────┬───────┘  │
                    │  │ holder) │          │          │
                    │  └────┬────┘          ▼          │
                    │  ┌────▼──────────────────────┐  │
                    │  │ Wi-Fi (2.4 GHz)           │  │
                    │  │  STT: Groq Whisper        │  │
                    │  │  LLM: Groq llama-3.3-70b  │  │
                    │  │       + Chitty personality│  │
                    │  │  TTS: OpenAI tts-1        │  │
                    │  └────┬──────────────────────┘  │
                    │       │                         │
  ┌──────────┐      │  ┌────▼─────┐  ┌─────────────┐  │
  │ MAX98357A│◀I2S1─│  │ audio out│  │ OLED face   │  │
  │ amp      │      │  │ 24 kHz   │  │ SSD1306 I2C │  │
  └────┬─────┘      │  └──────────┘  │ eyes/expr.  │  │
       │            │  ┌──────────┐  └─────────────┘  │
  ┌────▼─────┐      │  │ servo    │  ┌─────────────┐  │
  │ 50 mm    │      │  │ pan/tilt │  │ RGB LED     │  │
  │ 4Ω 5W    │      │  │ LEDC PWM │  │ (on-board)  │  │
  │ speaker  │      │  └──────────┘  └─────────────┘  │
  └──────────┘      └─────────────────────────────────┘
   (in base,            │  servos on GPIO4 (pan) / GPIO5 (tilt)
    not head)           │  OLED on I2C GPIO8/9 — see §4
```

Conversation loop (unchanged from the speaker, plus face + head):

```
IDLE (face: sleepy/blink, head: slow idle sway, LED dim blue)
  → wake word detected ("Hi ESP" today; "Hey Chitti" when a real
    model exists)
  → LISTENING (face: wide eyes / listening, head: turn toward
    sound — see CODE-PLAN.md §5 for the honest limit here,
    LED green, record until 1.5 s silence / 10 s)
  → THINKING (face: thinking dots, head: still, LED amber,
    Groq Whisper STT → Groq LLM with Chitty prompt)
  → SPEAKING (face: speaking mouth, head: nod once at start,
    LED white, OpenAI TTS → MAX98357A → speaker)
  → IDLE
  → ERROR (face: X eyes, LED red, 1.5 s, back to IDLE)
```

## 4. GPIO map — verified against the speaker project

Pins below are taken from the smart-speaker project's `main/config.h`
(2026-12-28). New pins (servos) were checked against the same
file and the board's known constraints. Nothing here contradicts
`config.h`.

| Function | Pin | Source | Notes |
| --- | --- | --- | --- |
| Mic INMP441 SCK (BCLK) | GPIO 16 | speaker `config.h` | I2S0 RX |
| Mic INMP441 WS | GPIO 18 | speaker `config.h` | I2S0 RX |
| Mic INMP441 SD | GPIO 17 | speaker `config.h` | I2S0 RX, L/R pin to GND = left channel |
| Amp MAX98357A BCLK | GPIO 19 | speaker `config.h` | I2S1 TX — **native USB D−**; see warning below |
| Amp MAX98357A LRC | GPIO 20 | speaker `config.h` | I2S1 TX — **native USB D+**; see warning below |
| Amp MAX98357A DIN | GPIO 21 | speaker `config.h` | I2S1 TX |
| Amp MAX98357A SD (shutdown) | GPIO 13 | speaker `config.h` | Was GPIO26 in Kiran's original table — **GPIO26 does not exist on the DevKitC-1 header** (GPIO26–32 are the flash/PSRAM bus). Driven high by code + 10k pull-up to 3V3 |
| OLED SSD1306 SDA | GPIO 8 | speaker `config.h` (reserved, no code yet) | I2C |
| OLED SSD1306 SCL | GPIO 9 | speaker `config.h` (reserved, no code yet) | I2C |
| Servo 1 — pan (head left/right) | **GPIO 4** | **new, this redesign** | LEDC PWM, 50 Hz. Was PTT in the old speaker design; freed 2026-12-28 when the button was removed. Not a strapping pin, not flash/PSRAM, not UART, not I2S/I2C |
| Servo 2 — tilt (head up/down, nod) | **GPIO 5** | **new, this redesign** | LEDC PWM, 50 Hz. Was the mute button; freed 2026-12-28. Same "free pin" reasoning as GPIO4 |
| Servo 3 — spare | not wired in v1 | — | If ever wired, first candidate is GPIO 6 (free, same reasoning) — **verify at build time**, do not assume |
| On-board RGB LED | GPIO 48 | speaker `config.h` | WS2812. Note: DevKitC-1 v1.1 boards moved it to GPIO38 — if the LED never lights, change `LED_GPIO` to 38 |
| External antenna | IPEX connector | speaker README | WROOM-1U board — **no PCB antenna**. Attach the external antenna or Wi-Fi barely works |

### Pins that must NOT be used

- **GPIO 26–32** — SPI flash/PSRAM bus inside the module, not on
  the header. Wiring anything here crashes the chip.
- **GPIO 33–37** — octal PSRAM on the N16R8.
- **GPIO 0, 3, 45, 46** — strapping pins (boot mode). Do not load
  them with servos/OLED.
- **GPIO 43, 44** — UART0, used by the UART USB port.
- **GPIO 19, 20** — already the amp's I2S lines. Consequence:
  the board's **native USB port is disabled while the amp is
  connected**. Flash and monitor ONLY over the **UART USB port**
  (the one marked UART). Do not use the native USB port for
  `idf.py flash monitor` while the amp is wired.

### GPIO verification result

- Servo pins GPIO4/GPIO5: **no conflict** with any pin in
  `config.h` (mic 16/17/18, amp 13/19/20/21, OLED 8/9,
  LED 48). Both were explicitly freed when the buttons were
  removed on 2026-12-28 (`config.h`: "GPIO4 and GPIO5,
  previously PTT and mute, are now free for other uses").
- OLED pins GPIO8/GPIO9: **reserved but unproven** — they are in
  `config.h` already, but no OLED code exists in the speaker
  project yet, so I2C on 8/9 has not been bench-tested. First
  build must verify the OLED actually answers on 8/9; if it
  does not, move SDA/SCL to GPIO10/GPIO11 and update `config.h`.
- No other free-pin claim in this document was tested on hardware.

## 5. Parts list — in hand vs still to buy

Prices are only given where they are already on record. Nothing
new is priced by guessing.

### Already in hand

| Part | Status |
| --- | --- |
| ESP32-S3 DevKitC-1 N16R8 board | In hand, delivered 25 Dec 2026 (Evelta #222646, ₹1,097.40 COD settled) |
| External antenna (for the WROOM-1U board) | Should be in the Evelta box — **check it is there**; Wi-Fi needs it |
| USB-C cable (data-capable) | Kiran has one — **must be data-capable, not charge-only**, for flashing + power |
| 400-point breadboard | In hand, delivered 28 Dec 2026 (photo shared). 30 rows — the ESP32 board is wide and leaves only 1–2 rows free each side, so mic/amp/OLED/servos will be tight. Kiran said "stick to this first" |
| Breadboard jumper wires | Ordered with the breadboard, in hand |

### Arriving 29 Dec 2026 (Amazon, Pay Later — already ordered)

These are the speaker-project orders placed 28 Dec 2026
(Pay Later total ₹2,350, due 5 Jan 2027). They are shared
between the smart speaker and Chitty — Chitty uses them all.

| Part | Price on record | Order |
| --- | --- | --- |
| INMP441 mic module | ₹304 | 404-9654634-0009147 |
| MAX98357A amp module | ₹399 (part of the ₹1,888 order) | in the ₹1,888 order |
| SG90 servos (×3: pan, tilt, 1 spare) | in the ₹1,888 order (per-servo price not in the mail) | in the ₹1,888 order |
| Woofer speaker, 50 mm, 4Ω, 5W (Electronic Spices 2-inch) | in the ₹1,888 order | in the ₹1,888 order |
| 0.96" OLED display SSD1306 I2C (in the same order) | in the ₹1,888 order | in the ₹1,888 order |
| Soldering kit + one unnamed ₹158 item | in the ₹1,888 / ₹158 orders | — |

Note on the speaker: this is the **50 mm, 5W, 4Ω** speaker, not
the 40 mm / 28 mm speakers in the earlier shortlists. It is
electrically fine on the 3W MAX98357A (the amp can only deliver
3W; the speaker has headroom — Kiran confirmed the impedance is
within limit). It goes in the **base**, not the head — a 50 mm
speaker does not fit the 64 × 44 × 56 mm head. The Pi version's
28 mm speaker is not ordered and is not needed.

### Still to buy — the only extra spend

| Part | Price | Why |
| --- | --- | --- |
| 5 V / 3 A power supply (USB-C, or 5 V barrel + cable) | ~₹350 (from the Pi shopping list; **not re-verified for this build — treat as an estimate**) | See §6 power budget. The board + amp + 2 servos together exceed what a laptop USB port can safely give |
| 10k resistor (amp SD pull-up to 3V3) | unknown (pennies; may already be in the soldering kit — check) | Keeps the amp on during boot, before the code drives GPIO13 high |
| 470 µF electrolytic capacitor (servo rail decoupling) | unknown | Across the servo 5 V/GND, close to the servos |
| 830-point breadboard MB102 (only if the 400-point gets cramped) | ₹69 (price from the cancelled Robocraze order 416494 list, 24 Dec 2026) | Kiran said stick to the 400-point first; buy this only if wiring gets cramped when OLED + servos are added |

**Total extra cost: ~₹350–450** (power supply, plus pennies for
the resistor/capacitor). Everything else is already in hand or
arriving 29 Dec.

### NOT needed any more (Pi version — do not buy)

Pi Zero 2 W WH (~₹2,700), microSD 32 GB (~₹350), USB desktop
mic (~₹199), USB OTG adapter (~₹100), Pi Camera Module 3
(~₹3,299), CSI cable (~₹200), HAT PCB (~₹576 + assembly).
Saving vs the Pi v1 build (~₹5,900): roughly ₹3,500–4,000,
mostly the Pi board itself.

## 6. Power budget

All figures are typical/datasheet values, not measured on
Kiran's hardware — measure the real draw on the first build.

| Load | Typical | Peak |
| --- | --- | --- |
| ESP32-S3 board (Wi-Fi on, WakeNet running) | 250–400 mA | 800 mA–1 A (loud speech / Wi-Fi TX peaks) |
| MAX98357A amp + 50 mm 4Ω speaker | ~100 mA quiet | ~600–800 mA at full 3W output |
| INMP441 mic + OLED SSD1306 | ~25 mA | ~30 mA |
| SG90 servo × 1 (moving) | ~150–250 mA | ~650 mA stall |
| SG90 servo × 2 (moving together) | ~300–500 mA | ~1.3 A stall (both stalled at once) |
| **Total, typical conversation** | **~0.7–1.2 A** | — |
| **Total, worst case (loud speech + both servos stalled)** | — | **~3 A** |

Rules that follow:

1. **5 V / 3 A supply minimum.** A laptop USB port (500 mA–900 mA)
   will brown out and reboot the board on loud speech. Use the
   5 V / 3 A supply for the finished build; a 5 V / 2 A supply is
   acceptable only for a bench test with servos unplugged.
2. **Servos do NOT take power from the DevKitC-1 5V pin.**
   Power them from a separate 5 V rail straight from the supply,
   with a common GND to the board. The board's 5V pin is a
   USB pass-through, not a servo supply.
3. **470 µF capacitor across the servo rail**, close to the
   servos, to absorb stall-current dips. Without it, a servo
   starting to move can dip the rail and reboot the ESP32.
4. **Never power a servo from 3V3.** SG90 needs 4.8–6 V.
5. **Breadboard rails are not a power bus.** The 400-point
   board's rails are thin; servo current through them is
   marginal. Run the servo 5 V/GND as direct wires from the
   supply, not through the breadboard rails, if the servos
   jitter or the board reboots when they move.
6. Amp VIN is 5 V; mic VDD is **3V3 only** (5 V will damage
   the INMP441); OLED VCC is 3V3 (check the module — most
   SSD1306 4-pin modules are 3.3–5 V tolerant, verify on the
   module Kiran receives).

## 7. What the Pi repo still gives us

`kirank1986/ai-desktop-companion` is not thrown away:

- **Chitty's personality / system prompt** — the Pi repo's
  prompts and behaviour notes are the starting point for the
  ESP32 LLM system prompt (CODE-PLAN.md §3).
- **Face expression designs** — the Pi OLED expressions (blink,
  listening, speaking, happy) are the design reference for the
  ESP32 face frames, redrawn in C.
- **Housing OpenSCAD** — the 100 × 100 × 109 mm housing shape
  is reused; only the base interior mount changes (ESP32 board
  instead of Pi Zero).
- **HAT PCB** — not reused. Do not order it.
- **AGENTS.md** (pushed 28 Dec 2026, commit 476490e3) — describes
  the Pi project; it needs a new version for the ESP32 project
  when the firmware work starts (see CODE-PLAN.md §7). Do not
  edit the Pi repo's AGENTS.md to describe ESP32 work — the
  ESP32 work lives in `firmware/` in this repo.

## 8. Risks — the three biggest

1. **The wake word still isn't "Hey Chitti" in the running firmware.**
   A trained microWakeWord model exists in `models/` (see §2.3 above),
   but it is not integrated or board-tested yet. Until then the build
   wakes on "Hi ESP" and Chitty answers to the wrong name on day one.
   Mitigation: integrate the model per CODE-PLAN.md, test it against
   real voice clips on the board, and keep the placeholder clearly
   labelled in the boot log (already done in the speaker code).
2. **No offline mode — Wi-Fi + cloud on every turn.** If Wi-Fi
   drops, or Groq/OpenAI is down, or the free-tier keys hit a
   limit, Chitty goes silent (ERROR state, red LED). The Pi
   version could still listen and speak offline. Mitigation:
   graceful ERROR face + a spoken "I'm having trouble connecting"
   only works if TTS is up — otherwise the OLED face is the only
   feedback. Keep the Groq free tier and OpenAI key healthy;
   do not demo Chitty where Wi-Fi is weak.
3. **Power / brownouts from servos + amp together.** The
   worst-case ~3 A peak is right at the limit of a 5 V / 3 A
   supply, and servo stall current through a breadboard is the
   classic cause of "it works until the head moves, then it
   reboots". Mitigation: separate servo rail + 470 µF cap
   (§6), test servos before the amp is at full volume, and
   never drive both servos to their end-stops at once in code
   (slew-rate-limit the movements — see CODE-PLAN.md §5).

Smaller risks: OLED on GPIO8/9 unproven (verify first build);
the 400-point breadboard is cramped for 6 modules (have the
₹69 MB102 as the fallback); the 50 mm speaker needs a bigger
base cut-out than the Pi's 28 mm speaker (housing rework later);
ESP-IDF v5.4 + esp-sr quirk (the `MALLOC_CAP_SIMD` shim in the
speaker's top-level `CMakeLists.txt` — keep it until the
project moves to IDF 5.5+).
