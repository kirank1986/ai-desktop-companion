# XiaoZhi AI as Chitty's backend — Backend Plan

**Researched:** 2026-12-28. **Decision:** Kiran chose XiaoZhi AI as the
backend for Chitty, with his own "Hey Chitti" microWakeWord model on
the device (hybrid path). This document is the backend half of that
decision. Nothing is flashed, registered, or paid for in this plan.

**Versions verified 2026-12-28:**
- Device firmware: `78/xiaozhi-esp32`, MIT licence, ~35,000 stars,
  ~8,700 forks. Latest release **v2.6.1, 24 Dec 2026** — 205 firmware
  variants for 170 board directories, built with ESP-IDF 6.1.0.
  Docs guide uses v2.6.0 (updated 2026-12-26).
- **ESP-IDF requirement: v6.0.1 or later; `release/v6.1` branch
  recommended. ESP-IDF 5.x is no longer supported.** This is a real
  conflict with Kiran's existing speaker project, which is on
  ESP-IDF v5.4 — see §6.
- Official docs: https://docs.xiaozhi.me (source repo
  `78/xiaozhi-docs`). Portal: https://xiaozhi.me
- Self-hosted server (community/official-adjacent):
  `xinnan-tech/xiaozhi-esp32-server`, MIT, latest release v0.9.9
  (last commit 25 Dec 2026, per directory listings checked
  2026-12-28). Forks exist (`zombaio/`, `Jehuty-ML/prd_xiaozhi_server`).

## 1. What XiaoZhi is, in one paragraph

XiaoZhi AI is a real-time voice + multimodal AI system for smart
hardware. The split is deliberate: **the ESP32 does the small jobs
— offline wake-word detection, audio capture, on-device AEC
(echo cancellation), Opus coding, on-screen expressions, local
peripheral control — and the cloud does the heavy jobs — speech
understanding, LLM generation, external tool orchestration.**
The device firmware and the open protocol live in `78/xiaozhi-esp32`;
the cloud agent platform is https://xiaozhi.me. Device-side tools
are exposed to the cloud LLM through MCP (Model Context Protocol),
and the cloud can also call its own MCP tools.

## 2. End-to-end flow (official cloud)

```
Mic (INMP441, 16 kHz mono)
  → on-device AFE: AEC + VAD + wake-word detection (ESP-SR, offline)
  → wake detected → record
  → Opus encode, 60 ms frames (~17 frames/sec)
  → WebSocket (or MQTT control + UDP audio) to xiaozhi.me backend
  → server: ASR (speech → text)
  → server: LLM (reply, with agent persona + memory + MCP tool calls)
  → server: TTS (reply → speech audio)
  → Opus audio back down the same WebSocket
  → decode → MAX98357A → speaker
  → OLED shows status / emotion / chat text in parallel
```

Key consequences for Chitty:

- **No conversation works without Wi-Fi and without the
  xiaozhi.me backend.** Same as the current Groq/OpenAI design —
  there is no offline mode in either version.
- **Voice leaves the home.** With the stock firmware, recordings
  go to the XiaoZhi cloud service (operated via tenclass —
  see §3). Do not put Chitty in a bedroom or anywhere private
  conversations happen unless Kiran accepts that.
- **Changing the model, voice, or persona never touches the
  firmware.** Those live on the server and take effect on save,
  for the next conversation.
- **The wake word is the opposite: it is local only.** It cannot
  be changed from the cloud; it is set in firmware
  (`menuconfig` / assets). That is why the "Hey Chitti" swap
  is a firmware job, not a console setting — see
  `HYBRID-INTEGRATION.md`.

## 3. The official portal — https://xiaozhi.me

### Account

- Open https://xiaozhi.me in a browser, click **Console**.
- **First login needs a mobile phone number + SMS verification
  code.** No email-only sign-up was found in the guides checked.
  Kiran will need his phone in hand (the number is his to give;
  it is not recorded in this plan).
- After sign-in, the Console is the agent-management platform:
  **Agents → Devices → Role → Model & memory**, plus a
  **Firmware Builder** (build a prebuilt firmware in the browser
  for a chosen board/display, no local toolchain needed).

### GitHub verification — the step that unlocks the good models

- In the Console, under the avatar menu: **GitHub Verification
  → Link GitHub → Authorize tenclass**. GitHub sends a
  verification email; enter its code on the page.
- This is an account-level verification, not a code change.
  Kiran's GitHub account is `kirank1986` — that is the account
  to link.
- What it changes (verified from two independent vendor docs,
  Hiwonder, checked 2026-12-28):

| Feature | Unverified account | GitHub-verified account |
|---|---|---|
| Language model | XiaoZhi Lite only | XiaoZhi Lite, Qwen 3.6, DeepSeek V4, Doubao Seed 2.0 |
| Bound devices | 10 | 100 |
| Official services | Weather, Music, Knowledge Base | Weather, Joke, Music, News, Knowledge Base |

- **Do this verification even for the first test.** Without it,
  Chitty can only use XiaoZhi Lite, which is the weakest model
  on offer.

### Device registration / binding

1. Flash firmware, power the board. First boot creates a Wi-Fi
   hotspot named **`Xiaozhi-XXXX`** (XXXX = last digits of the
   MAC). Join it from a phone, open **http://192.168.4.1**,
   pick a **2.4 GHz** network, enter its password. (ESP32-S3
   has no 5 GHz Wi-Fi.)
2. The board connects, then enters `activating`. It **speaks
   the 6-digit activation code one digit at a time in English**
   (wake it again to hear it repeated); the same digits are in
   the serial log and/or on the OLED. The code expires — use
   the code currently shown; if it expired, reboot and take
   the new one.
3. In the Console: **Agents → (create/select an agent) →
   Devices → Link new device → enter the 6-digit code → Link.**
   If asked for a device edition, select **Open Source**.
4. The device appears in the Console device list and is bound
   to that agent. Binding is once; later boots connect
   automatically. Unbinding is also in the Console.

### How the device finds the server (OTA)

- Firmware default OTA URL (Kconfig `OTA_URL`):
  **`https://api.tenclass.net/xiaozhi/ota/`**
- On every connection the device sends one HTTP request there.
  The OTA JSON response decides: activation (`code`,
  `message`, `challenge`, `timeout_ms`), the WebSocket URL +
  token (written to the `websocket` namespace in NVS), server
  time, and firmware-update availability. The token is
  refreshed on every connection, so switching servers in the
  Console needs only a restart, not re-provisioning.
- **Do not change `OTA_URL` for the official-cloud build.**
  Changing it is exactly how you point the firmware at a
  self-hosted server instead (§5).

### What is configured where

| Setting | Where | Takes effect |
|---|---|---|
| Language model (Lite / Qwen 3.6 / DeepSeek V4 / Doubao Seed 2.0) | Console → Model & memory | On save, next conversation |
| Language (30+ incl. English, Mandarin, Japanese, Cantonese…) | Console → Role | On save |
| Voice (6 voice options, previewable; voice settings) | Console → Role | On save |
| Persona / system prompt (Markdown, "Custom" switch to edit directly) | Console → Role / Personality | On save |
| Memory (on/off; remembers across conversations) | Console → Model & memory | On save |
| Official services (weather, music, news, knowledge base…) | Console | On save |
| Wake-word scheme + custom wake word | Firmware `menuconfig` | After rebuild + flash |
| OTA server address | Firmware `menuconfig` (`OTA_URL`) | After rebuild + flash |
| Wi-Fi SSID/password | Device hotspot http://192.168.4.1 | After reboot |

**For Chitty:** the persona in the Console is where Chitty's
character lives in this design — e.g. "You are Chitty, a small
friendly desktop robot companion… Answer briefly, in one or two
short spoken sentences…" (full prompt in
`chitty-esp32-redesign/CODE-PLAN.md` §3). Set language to
English, pick a warm voice, and turn memory **off** for the
first test (memory on is a privacy + surprise-answers risk
until the persona is settled).

## 4. Cost — is the backend free?

**Short answer: the firmware and the official console are free
to use as documented; no price, subscription, or payment page
was found in the sources checked on 2026-12-28. That is not
the same as "unlimited forever".**

What the sources actually say:

- Firmware: MIT licence, "free, including for commercial
  purposes" (upstream README).
- Official server (`xiaozhi.me`): "has pre-integrated ASR +
  LLM + TTS complete pipeline; you can register and use it
  directly for free" (Yahboom guide); "the official service
  uses Qwen real-time model free quota by default" (same
  guide). A 2026-12-28 field report of a first XiaoZhi build
  says: "from plugging the board in to having a working chat
  assistant, I spent exactly zero on model fees."
- **No published quota, rate limit, or per-minute price was
  found in the docs searched.** Do not assume there is none.
  Free tiers on this kind of service commonly carry a daily
  conversation cap, a per-device cap, or a fair-use limit that
  only shows up in the Console once the account is created.
- **Action before relying on it:** after creating the account,
  check the Console for any quota / usage page and note the
  numbers. If a cap appears, that is the moment to decide
  between staying on the official cloud, switching to a
  self-hosted server with Kiran's own API keys (§5), or going
  back to the direct Groq/OpenAI design (where the cost is
  Kiran's own Groq free tier + OpenAI key, already known).
- Kiran pays nothing in this plan — no card, no key, and no
  purchase is made here. The only "payment" that could ever
  arise is a third-party LLM bill on a self-hosted server,
  which is §5's cost, not the official cloud's.

## 5. Self-hosted server — the alternative backend

**Repo:** `xinnan-tech/xiaozhi-esp32-server` (Python backend;
forks: `zombaio/xiaozhi-esp32-server`,
`Jehuty-ML/prd_xiaozhi_server`). MIT licence. Also free
software; the cost is the machine it runs on plus any
third-party API keys it calls.

**What it is:** the same backend the official cloud runs, as
code Kiran can run himself. Device → WebSocket
`ws://<host>:8000/xiaozhi/v1/` for voice; OTA endpoint
`http://<host>:8003/xiaozhi/ota/` (simple/server-only mode)
or `:8002/xiaozhi/ota/` (full-module mode). Firmware points
at it by changing `OTA_URL` in `main/Kconfig.projbuild`
(default `https://api.tenclass.net/xiaozhi/ota/` → e.g.
`http://192.168.1.25:8002/xiaozhi/ota/`), then rebuilding.

**Two deployment modes (from the server docs):**

| Mode | What you get | Needs |
|---|---|---|
| Simplified / server-only | Single-agent dialogue, config in files, no database | 2 cores, 2 GB RAM if all APIs; 2 cores, 4 GB if running FunASR locally. Docker, ~10 min setup (one guide). |
| Full module | Multi-user, multi-agent, web console (manager-web), MySQL + Redis | 4 cores, 8 GB RAM if running FunASR locally; 2 cores, 4 GB if all APIs. |

**Providers it can call (from its source/docs):** OpenAI,
Alibaba Qwen/Bailian, DeepSeek, Google Gemini, Zhipu (GLM),
iFlytek, Volcano Engine, Groq (ASR only in the listing
checked), MiniMax (TTS/voices), Ollama / LM Studio (local
LLM), plus OpenAI-compatible custom endpoints. ASR can be
local (FunASR, Sherpa, Vosk) or API; TTS can be EdgeTTS,
FishSpeech, etc. **Entry-level free config exists:** local
FunASR + a free-tier LLM (e.g. GLM-4-Flash, Gemini free tier)
+ EdgeTTS — "suitable for personal/home use, no additional
payment required" per the server README.

**Is it realistic for Kiran? Not as the first step.**

- Kiran has no always-on home server, NAS, or mini-PC on
  record, and his host is Windows. Running the server means
  a machine that is on whenever Chitty is on (Docker on
  Windows, or WSL2 + Docker, or a cheap VPS — a VPS adds a
  monthly cost and puts voice on the public internet).
- The server only works on the home LAN by default
  (`ws://192.168.x.x:8000/...`). Reaching it from outside
  the house needs a public IP / reverse proxy / WSS + SSL
  certificate — real setup work, and a security surface to
  maintain. The server docs themselves warn: the software
  "has not passed a network security evaluation; do not use
  in production" and "do not expose default development
  settings publicly".
- **Recommendation:** start on the official cloud (§3–4).
  Revisit self-hosting only if (a) the official quota bites,
  (b) Kiran wants voice to stay in the house for privacy, or
  (c) he wants Groq/OpenAI specifically as the LLM (the
  official console does not offer Groq as an LLM — Groq is
  only an ASR option in the self-hosted server's provider
  list; the direct Groq/OpenAI firmware he already has is
  the way to keep Groq as the LLM).
- If self-hosting is ever chosen, the firmware change is
  small (one `OTA_URL` string + rebuild) and the wake-word
  work in `HYBRID-INTEGRATION.md` is unchanged — the wake
  engine lives on the device either way.

## 6. The board that matches Kiran's hardware exactly

**Firmware board: `bread-compact-wifi`** (128×32 OLED) or
**`bread-compact-wifi-128x64`** (128×64 OLED — Kiran's
display is 0.96" SSD1306 128×64, so this is the variant).

Official docs guide "Build a basic ESP32-S3 breadboard
XiaoZhi" (docs.xiaozhi.me, updated 2026-12-26, firmware
v2.6.0) uses exactly: ESP32-S3-DevKitC-1 WROOM-1 N16R8
(16 MB flash, 8 MB PSRAM), INMP441, MAX98357A, SSD1306,
and was independently verified 2026-12-14 on an
ESP32-S3-N16R8 + ICS43434/MAX98357A board flashed with the
official `bread-compact-wifi` firmware as-is — provisioning,
binding, wake-up and conversation all worked.

**Its pin map (v2.6.0, from the official docs) — this is the
pin map the prebuilt firmware expects:**

| Function | XiaoZhi `bread-compact-wifi` pin |
|---|---|
| INMP441 WS | GPIO 4 |
| INMP441 SCK | GPIO 5 |
| INMP441 SD | GPIO 6 (L/R to GND, left channel) |
| INMP441 VDD | 3V3 |
| MAX98357A DIN | GPIO 7 |
| MAX98357A BCLK | GPIO 15 |
| MAX98357A LRC | GPIO 16 |
| MAX98357A VIN | 5V (DevKitC-1 USB 5V node) |
| OLED SDA | GPIO 41 |
| OLED SCL | GPIO 42 |
| OLED | I2C, address 0x3C, 3V3 |
| Buttons | BOOT = GPIO 0, volume up = GPIO 40, volume down = GPIO 39 (all to GND) |
| Lamp LED | GPIO 18 → resistor → LED |
| Power | Board via UART USB port; mic + OLED 3V3 only (5V damages INMP441) |

**This is NOT Kiran's current wiring.** His speaker project
uses mic 16/17/18, amp 19/20/21, OLED 8/9, servos 4/5
(`esp32-smart-speaker/main/config.h`). The two maps collide
head-on: XiaoZhi's mic WS/SCK are GPIO 4/5 — the exact pins
the Chitty redesign assigned to the pan/tilt servos. See
`HYBRID-INTEGRATION.md` §2 for the rewire plan. Do not flash
`bread-compact-wifi` onto the current wiring and expect sound.

**Speaker note:** the docs guide uses an 8Ω 3W speaker;
Kiran's is 50 mm, 4Ω, 5W. That is electrically fine — the
MAX98357A can only deliver 3W, so the speaker has headroom
(Kiran already confirmed the impedance is within limit).
It goes in the base, not the head, as before.

## 7. What the backend does NOT do

- It does not run the wake word — that is on-device, offline,
  ESP-SR (see hybrid doc).
- It does not move the servos by itself — servo movement is
  either a device-side MCP tool the LLM can call, or local
  code on state changes (see hybrid doc §5). The server
  cannot drive a servo directly.
- It does not draw the OLED face — the device's display
  driver does that (`OledDisplay`, `SetEmotion`,
  `SetChatMessage`); the server only sends text + state.
- It does not store Kiran's Groq/OpenAI keys — those belong
  to the old direct design and are not used in this design.
  The LLM/TTS keys, if any, live on the server side, not on
  the device.
- It does not work without the internet. There is no offline
  conversation mode.

## Sources (checked 2026-12-28)

- https://github.com/78/xiaozhi-esp32 — README, releases
  (v2.6.1, 24 Dec 2026)
- https://docs.xiaozhi.me/en/hardware/breadboard-esp32-s3.html
  — breadboard build, v2.6.0, updated 2026-12-26
- https://docs.xiaozhi.me/en/development/build-firmware.html
  — local build, ESP-IDF release/v6.1, v2.6.0
- https://xiaozhi.me — portal (Console, account, binding;
  via vendor guides, not a live login — no account was
  created in this research)
- Hiwonder NexbitAl / WonderLLM docs — GitHub verification
  table (Lite vs Qwen 3.6 / DeepSeek V4 / Doubao Seed 2.0,
  10 vs 100 devices)
- Yahboom agent-configuration guides — OTA fields, console
  model/voice/persona, Qwen free quota, wake-word schemes
- https://github.com/xinnan-tech/xiaozhi-esp32-server
  (via `zombaio/` and `AfryMask/` mirrors + BYOAIK/UgliAI
  summaries) — self-hosted server, ports, providers,
  deployment modes
- https://www.eastwutong.com/en/projects/xiaozhi-esp32/ —
  independent verification 2026-12-14, 6-digit spoken
  activation code, `bread-compact-wifi` on N16R8
