# Chitty — Desktop Companion Robot (ESP32-S3)

A small desk companion robot with **real voice conversation**: wake word →
speech-to-text → LLM brain → text-to-speech — plus an expressive OLED face
and a pan-tilt head that nods and turns. No wheels, no walking.

> **v1 starts WITHOUT a camera.** What works: voice AI ("Hey Chitty"),
> OLED face, pan-tilt servos, nod. What is lost for now: face-follow,
> person detection and vision. A camera later is harder on this board
> (the DevKitC-1 has no camera connector) — treat it as a separate
> future decision, not a v1 add-on.

## Hardware — ESP32-S3 only

| Part | Detail |
| --- | --- |
| Board | ESP32-S3 DevKitC-1 N16R8 (16 MB flash, 8 MB PSRAM, WROOM-1U — external antenna required, no PCB antenna) |
| Microphone | INMP441 I2S digital mic (I2S0: SCK GPIO16, WS GPIO18, SD GPIO17, L/R to GND) |
| Amplifier | MAX98357A I2S 3 W Class D amp (I2S1: BCLK GPIO19, LRC GPIO20, DIN GPIO21, SD GPIO13) |
| Speaker | 50 mm, 4 Ω, 5 W woofer — in the base, not the head (the amp delivers 3 W max, so the speaker has headroom) |
| Face | 0.96" OLED SSD1306 128×64, I2C (SDA GPIO8, SCL GPIO9 — verify on first build; fallback GPIO10/11) |
| Head | SG90 servos ×2: pan GPIO4, tilt GPIO5 (LEDC PWM, 50 Hz; spare servo unwired). Angle limits in code: pan 30–150°, tilt 45–135° |
| Power | 5 V / 3 A supply minimum. Servos on a separate 5 V rail with common GND and a 470 µF capacitor — never from the board's 5 V pin, never from 3V3. A laptop USB port is not enough for the finished build |
| Breadboard | 400-point board first; an 830-point MB102 is the fallback only if wiring gets cramped |

**Flash and monitor only via the UART USB port.** GPIO19/20 are the amp's
I2S lines, which disable the board's native USB port while the amp is
connected. The USB-C cable must be data-capable, not charge-only.

Full pin table, build order and troubleshooting: [`docs/esp32/WIRING.md`](docs/esp32/WIRING.md).
Full redesign (gains, losses, power budget): [`docs/esp32/REDESIGN.md`](docs/esp32/REDESIGN.md).
Firmware plan: [`docs/esp32/CODE-PLAN.md`](docs/esp32/CODE-PLAN.md).

## Backend — XiaoZhi AI (xiaozhi.me)

Chitty's backend is **XiaoZhi AI** — open-source ESP32 firmware
([78/xiaozhi-esp32](https://github.com/78/xiaozhi-esp32), MIT, v2.6.1)
plus the cloud agent platform at [xiaozhi.me](https://xiaozhi.me).
The device does wake-word detection, audio capture, echo
cancellation and Opus coding; the XiaoZhi cloud does ASR, LLM and
TTS. Full plan: [`docs/xiaozhi/BACKEND-PLAN.md`](docs/xiaozhi/BACKEND-PLAN.md).
Hybrid integration (Hey Chitti wake model + XiaoZhi backend):
[`docs/xiaozhi/HYBRID-INTEGRATION.md`](docs/xiaozhi/HYBRID-INTEGRATION.md).
Step-by-step: [`docs/xiaozhi/SETUP-CHECKLIST.md`](docs/xiaozhi/SETUP-CHECKLIST.md).

```
"Hey Chitti" ──► XiaoZhi firmware ──► xiaozhi.me cloud ──► speaker
 (wake word)      (mic, AEC, Opus)     (ASR → LLM → TTS)
```

- **Account already created (2026-12-28):** xiaozhi.me Console, signed
  in with Google as embeddedkk@gmail.com. **GitHub verification done**
  (kirank1986) — advanced models unlocked: Qwen 3.6, DeepSeek V4,
  DouBao Pro, plus XiaoZhi Lite; 100 devices. No device bound yet.
- **Marathi supported:** XiaoZhi v2.5.0+ supports Marathi (mr-IN) —
  set the language in the Console and pick a Marathi-capable voice.
  Wake phrase stays "Hey Chitti".
- **Phase 1 first:** rewire to XiaoZhi's `bread-compact-wifi-128x64`
  pins (mic GPIO 4/5/6, amp GPIO 7/15/16, OLED GPIO 41/42, servos
  move to GPIO 10/11), flash the prebuilt v2.6.1 firmware, bind with
  the spoken 6-digit code. **Do not flash it onto the old speaker
  wiring** — the pin maps collide (see HYBRID-INTEGRATION.md §2).
- **Phase 2 (hybrid):** swap the stock wake engine for the
  microWakeWord "Hey Chitti" model in `models/` (see Wake word below).
  XiaoZhi needs ESP-IDF 6.0.1+ / release/v6.1 for a source build —
  the speaker baseline is on IDF 5.4, so a new toolchain is needed
  for Phase 2 (not for Phase 1 prebuilt firmware).
- **Wi-Fi and cloud are required on every turn.** There is no offline
  mode: if Wi-Fi drops, Chitty goes silent except for the OLED face.
  Voice is sent to the XiaoZhi cloud (tenclass).

The earlier direct pipeline (INMP441 → Groq Whisper → Groq LLM →
OpenAI TTS, in the ESP32 smart-speaker project) is the fallback /
baseline design, not Chitty's backend. Chitty uses XiaoZhi.

## Voice pipeline (real conversation, not keywords)

- **Wi-Fi and cloud are required on every turn.** The ESP32-S3 cannot run
  Whisper or an offline TTS voice on-chip, so there is no offline mode:
  if Wi-Fi drops, Chitty goes silent except for the OLED face. Voice
  is sent to the XiaoZhi cloud for ASR/LLM/TTS.
- The brain keeps **conversation history** (last 4 turns), so follow-ups
  work: *"What's the weather in Hyderabad?" → "What about tomorrow?"*
- Answers are generated fresh each time, not picked from a script.
- Chitty's personality lives in the agent settings in the XiaoZhi
  Console (Role / Personality) — see
  [`docs/xiaozhi/BACKEND-PLAN.md`](docs/xiaozhi/BACKEND-PLAN.md) §3.
  Keep answers short enough to speak aloud.
- **No push button, no PTT.** Wake-word only. There is no mute button
  in v1 either.

## Wake word — "Hey Chitti"

A real "Hey Chitti" microWakeWord model was trained on 2026-12-28 and is
in this repo: [`models/hey_chitti.tflite`](models/hey_chitti.tflite)
(63 KB, 5,000 training steps) + [`models/hey_chitti.json`](models/hey_chitti.json)
(probability cutoff 0.85, sliding window 5, tensor arena 18,689 bytes).
It was trained from 74 real voice clips and has **not** been integrated
into the firmware or tested on the board yet.

Until integration is done, firmware built from the speaker baseline wakes
on the placeholder **"Hi ESP"** — saying "Hey Chitti" will not wake it.
Details: [`docs/esp32/wake-word-note.md`](docs/esp32/wake-word-note.md).

## Status — honest, as of 2026-12-28

- ESP32-S3 board: in hand (delivered 25 Dec 2026).
- Mic, amp, servos, speaker, OLED: ordered 28 Dec 2026, arriving 29 Dec 2026.
- Wake model: trained and in `models/`, not yet integrated or board-tested.
- Firmware: **not in this repo yet.** The plan to adapt the build-verified
  ESP32 smart-speaker firmware into `firmware/` (face + servo modules) is
  in [`docs/esp32/CODE-PLAN.md`](docs/esp32/CODE-PLAN.md). No hardware
  run of Chitty firmware has happened yet.
- Housing: `housing/` is the earlier 100×100×109 mm design. Its shape is
  reused, but its base interior was made for the old board — a new ESP32
  mount plate is needed before printing, and it has not been designed yet.
  The camera hole in the head is unused in v1.

## The Raspberry Pi version was removed — 2026-12-28

Chitty was redesigned for the ESP32-S3 on 2026-12-28. **All Raspberry Pi
code, the Pi HAT PCB (KiCad + Gerbers) and the Pi Python checks/tests were
removed from this repo on that date.** The Pi Zero 2 W is no longer needed,
the Pi HAT PCB is **not to be ordered**, and the Pi hardware review no
longer blocks anything. Do not re-add Pi files to this repo.

## Setup (when the firmware lands in `firmware/`)

1. Set Wi-Fi (2.4 GHz), your Groq API key and your OpenAI API key in
   menuconfig (`idf.py menuconfig`). **Never commit keys to this repo.**
2. Build: `idf.py build` (ESP-IDF v5.4).
3. Flash + monitor over the UART USB port: `idf.py -p <UART port> flash monitor`.
4. Say "Hi ESP" until the "Hey Chitti" model is integrated, then "Hey Chitti".

## Costs

No prices are promised here beyond the parts list in
[`SHOPPING_LIST.md`](SHOPPING_LIST.md). Groq's free tier and OpenAI's
pay-per-use TTS apply per their own pricing pages — check them before
heavy use.
