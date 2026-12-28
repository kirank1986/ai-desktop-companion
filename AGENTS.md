# AGENTS.md — Chitty on ESP32-S3

Project contract for coding agents working in this repo.
Chitty is an ESP32-S3 desktop companion robot. **There is no Raspberry Pi
in this project any more** — the Pi version was removed on 2026-12-28.
Do not re-add Pi code, Pi HAT files, or Python Pi code to this repo.

## Board and stack

- **Board only:** ESP32-S3 DevKitC-1 N16R8 (16 MB flash, 8 MB PSRAM).
- **Language/framework only:** C, ESP-IDF. XiaoZhi v2.6.1 needs
  ESP-IDF 6.0.1+ / release/v6.1 for a source build (the speaker
  baseline is on 5.4 — do not mix the two toolchains). No Python
  firmware, no Linux.
- **Firmware lives in:** `firmware/` (ESP-IDF project; see `docs/esp32/CODE-PLAN.md`).
  It is not in the repo yet — the code plan is the first step; do not claim
  firmware exists until it is actually committed there.
- **Wake word:** "Hey Chitty" via microWakeWord, model in `models/hey_chitti.tflite`
  + `models/hey_chitti.json` (cutoff 0.85). microWakeWord replaces WakeNet;
  it does not plug into it. Until the model is integrated, the speaker
  baseline wakes on the placeholder "Hi ESP" — keep that labelled clearly
  in the boot log and never claim "Hey Chitti" works before it is tested
  on the board.
- **Backend:** XiaoZhi AI (xiaozhi.me) — firmware `78/xiaozhi-esp32`
  v2.6.1, cloud ASR/LLM/TTS. Account created 2026-12-28
  (embeddedkk@gmail.com, GitHub-verified kirank1986; Qwen 3.6 /
  DeepSeek V4 / DouBao Pro unlocked). No device bound yet.
  See `docs/xiaozhi/BACKEND-PLAN.md` and `HYBRID-INTEGRATION.md`.
  Phase 1: stock XiaoZhi on `bread-compact-wifi-128x64` pins.
  Phase 2: hybrid — swap wake engine for microWakeWord
  (`models/hey_chitti.tflite`). The direct Groq/OpenAI pipeline
  is the speaker baseline only, not Chitty's backend.
- **Voice pipeline (XiaoZhi):** INMP441 mic → on-device AFE/AEC →
  Opus → WebSocket to xiaozhi.me → ASR → LLM (agent persona in
  Console) → TTS → MAX98357A amp. Cloud on every turn; no offline
  STT/TTS. Marathi (mr-IN) is supported in the Console.
- **Interaction:** wake-word only. **No push button, no PTT, no mute button.**
- **Face:** OLED SSD1306 128×64, I2C. On the speaker wiring it
  was GPIO8/9; on XiaoZhi's map it is GPIO41/42. Use XiaoZhi's
  native `SetEmotion()` / `SetChatMessage()` for v1.
- **Head:** SG90 servos, pan/tilt on LEDC PWM 50 Hz. On the
  speaker wiring they were GPIO4/5; on XiaoZhi's
  `bread-compact-wifi-128x64` map GPIO4/5 are the mic, so servos
  move to GPIO10/11 (verify against the v2.6.1 board config at
  build time).
  Angle limits in code: pan 30–150°, tilt 45–135°. Slew-rate-limit moves.
- **State machine:** one function changes state and updates LED + face +
  head together, so they can never disagree. Face/head updates must never
  block the audio path.

## Pins — do not use

- GPIO26–32: flash/PSRAM bus, not on the header. GPIO33–37: octal PSRAM.
- GPIO0/3/45/46: strapping pins. GPIO43/44: UART0.
- GPIO19/20 are the amp's I2S lines: native USB is disabled while the amp
  is connected — **flash and monitor only via the UART USB port**.

## Rules

- **Breadboard first.** No new PCB until the breadboard build works reliably.
  The Pi HAT PCB is dead — do not order it, do not reference it as a design.
- **v1 has no camera.** Do not add camera code or face-follow.
- **No secrets in the repo, ever.** Wi-Fi SSID/password, Groq and OpenAI keys
  go in menuconfig / `sdkconfig` only — `sdkconfig` is gitignored. Never paste
  a key into source, docs, or a commit message.
- **No prices invented.** Only quote prices already on record in
  `SHOPPING_LIST.md` / `docs/esp32/REDESIGN.md`; mark estimates as estimates.
- **No hardware claims without a run.** Do not claim a build, a flash, a
  conversation, or a wake-word detection happened until it actually did,
  on the real board, with the log to show for it.
- **Verify before finishing:** `idf.py build` with zero warnings, plus
  `tools/preflight.sh` and the host tests in `firmware/tools/` when they
  exist. Report the exact binary size and the test result.
- **Keep the speaker baseline readable.** Face (`face.c`) and servo
  (`servo.c`) code goes in separate modules; do not rewrite the
  STT/LLM/TTS flow to add them.
- **One mic, no sound localisation.** Do not promise "look toward sound" —
  a single INMP441 cannot tell left from right.
