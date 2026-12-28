# Setup checklist — Chitty on XiaoZhi backend + "Hey Chitti" wake word

**Date:** 2026-12-28. **Order matters — do the phases in order.**
Do not skip Phase 1. **Update 2026-12-28: the XiaoZhi account IS created**
(xiaozhi.me Console, Google sign-in embeddedkk@gmail.com, GitHub
verification done for kirank1986 — Qwen 3.6 / DeepSeek V4 / DouBao Pro
unlocked). No device bound yet, nothing flashed. The model
`hey_chitti.tflite` + `hey_chitti.json` is trained and in this repo
under `models/` (5,000 steps, 63 KB, cutoff 0.85).

**Legend:** 🔑 = needs Kiran's own account / phone / decision.
🔧 = build/flash work. ✅ = success check — do not move on
until it passes.

## Phase 0 — Before touching anything (15 min)

- [ ] 🔑 **Decide the agent persona now** (it is set in the
  Console later, but write it down first): Chitty, small
  friendly desktop robot, brief spoken answers, warm and a
  little playful, never claims to be human. Full prompt in
  `chitty-esp32-redesign/CODE-PLAN.md` §3.
- [ ] **Check the parts:** ESP32-S3 DevKitC-1 N16R8 + external
  antenna in the box, INMP441, MAX98357A, 50 mm 4Ω 5W speaker,
  0.96" SSD1306 128×64 OLED, SG90 servos ×2 (+1 spare),
  400-point breadboard + jumpers, data-capable USB-C cable,
  5 V / 3 A power supply (buy if not already owned — see
  redesign §5, ~₹350 estimate).
- [ ] **Check the model:** `models/hey_chitti.tflite` +
  `models/hey_chitti.json` in this repo (trained 2026-12-28).
  Phase 1 does not need it — proceed anyway.
- [ ] **Photograph the current wiring** before rewiring, so
  the speaker project can be rebuilt if needed.

## Phase 1 — XiaoZhi as-is (fallback AND foundation) (~0.5–1 day)

### 1a. Rewire to XiaoZhi pins 🔧

- [ ] Power off. Rewire per `HYBRID-INTEGRATION.md` §2 /
  official docs `bread-compact-wifi-128x64`:
  mic WS→GPIO 4, SCK→GPIO 5, SD→GPIO 6 (L/R→GND, VDD→3V3);
  amp DIN→GPIO 7, BCLK→GPIO 15, LRC→GPIO 16 (VIN→5V);
  OLED SDA→GPIO 41, SCL→GPIO 42 (VCC→3V3, addr 0x3C).
- [ ] **Leave the servos unwired for Phase 1.** (Their old
  pins GPIO 4/5 are now the mic.)
- [ ] ✅ Check: no rail shorts, amp outputs not grounded,
  no wire one pin out. Photograph the new wiring.

### 1b. Flash the prebuilt firmware 🔧

- [ ] Download the v2.6.1 release firmware ZIP for
  **`bread-compact-wifi-128x64`** from
  https://github.com/78/xiaozhi-esp32/releases
  (each ZIP contains `merged-binary.bin`), **or** use the
  Firmware Builder in the xiaozhi.me Console (choose board
  Bread Compact Wi-Fi, 128×64, language English, pick a
  wake word from the list).
- [ ] Flash with Espressif Flash Download Tool (ESP32-S3,
  WorkMode Develop, LoadMode UART, `merged-binary.bin`
  at address 0x0) over the **UART USB port**.
- [ ] ✅ Check: board boots, OLED lights, startup sound
  plays, no reboot loop.

### 1c. Account + GitHub verification 🔑

- [ ] 🔑 Go to https://xiaozhi.me → **Console**. Register
  with **Kiran's mobile number** + SMS code. (Keep the
  phone nearby; the code is time-limited.)
- [ ] 🔑 In the Console, avatar menu → **GitHub Verification
  → Link GitHub → Authorize tenclass**, using GitHub
  account **`kirank1986`**. Complete the GitHub email
  verification code step.
- [ ] ✅ Check: Console now offers Qwen 3.6 / DeepSeek V4 /
  Doubao Seed 2.0 (not just XiaoZhi Lite). If it still
  shows Lite only, the GitHub verification did not stick
  — redo it before continuing.
- [ ] 🔑 **Check the Console for any quota / usage page**
  and note the numbers (see BACKEND-PLAN.md §4 — no quota
  was published in the docs checked; find out from the
  account itself).

### 1d. Provision Wi-Fi + bind the device 🔑

- [ ] 🔑 On the phone, join the hotspot **`Xiaozhi-XXXX`**,
  open **http://192.168.4.1**, pick the **2.4 GHz** home
  Wi-Fi, enter its password.
- [ ] 🔑 Listen for / read the **6-digit activation code**
  (spoken digit by digit, and/or on the OLED, and/or in
  the serial log). It expires — use the current one.
- [ ] 🔑 Console → Agents → create/select an agent →
  Devices → **Link new device** → enter the 6 digits →
  Link. Edition: **Open Source**.
- [ ] ✅ Check: device appears in the Console device list,
  bound to the agent.

### 1e. Configure the agent + first conversation 🔑

- [ ] 🔑 Console → Role: language **English**, voice
  (preview the 6 options, pick a warm one), persona =
  Chitty prompt (Phase 0). Model & memory: model
  **DeepSeek V4** (rich personality) or **Qwen 3.6**
  (fast); **memory OFF** for the first test.
- [ ] Press **BOOT** on the board to start a conversation
  (before testing the wake word — the docs say to do
  this first).
- [ ] ✅ Check: speak a question, hear a reply, OLED shows
  status/emotion/chat text, no restart during playback.
  If the board restarts on loud playback: lower the volume
  first, then check USB supply/cable and shorts.
- [ ] ✅ Check: wake with the **stock wake word** and hold
  a second conversation hands-free.
- [ ] **Stop here if anything above failed.** The problem
  is wiring / account / backend — not the "Hey Chitti"
  model. Fix it before Phase 2.

## Phase 2 — ESP-IDF 6.1 toolchain (Windows) 🔧

Needed only because Phase 3 changes source code. Skip if
staying on prebuilt firmware.

- [ ] Install ESP-IDF **`release/v6.1` branch** (not the
  `v6.1` tag — known C3 Wi-Fi issue with the tag, per
  upstream): `git clone --branch release/v6.1 --recursive
  https://github.com/espressif/esp-idf.git`, or the VSCode
  ESP-IDF plugin / Windows installer. Kiran's host is
  Windows — the VSCode plugin is the recommended route
  in the XiaoZhi docs.
- [ ] Clone firmware source at the pinned version:
  `git clone --branch v2.6.0 https://github.com/78/xiaozhi-esp32.git`
  (v2.6.0 is the version the docs guide uses; v2.6.1 is the
  latest release — pick one and record it; do not mix).
  Note: upstream says ESP-IDF 5.x is **not supported** —
  do not try to build this tree with the IDF 5.4 install
  from the speaker project.
- [ ] ✅ Check: `python scripts/build.py --list-boards`
  runs, and a clean `python scripts/build.py
  bread-compact-wifi-128x64 --language en` builds with
  zero errors **before any Chitty change**. If the stock
  tree does not build, stop — the toolchain is the problem.

## Phase 3 — Custom board `chitty-compact-wifi` 🔧

- [ ] Copy `main/boards/bread-compact-wifi/` →
  `main/boards/chitty-compact-wifi/`; register with
  `DECLARE_BOARD`; select it in `menuconfig`.
  (Docs: "Make a new board instead of editing
  `bread-compact-wifi`"; "Never override an existing
  board's config directly".)
- [ ] Add servo pins to the board config: **GPIO 10 (pan),
  GPIO 11 (tilt)** — first verify in the v2.6.1 board
  config that 10/11 are unassigned. If taken, use
  GPIO 12/13/14 after the same check.
- [ ] Wire the servos (separate 5 V rail, common GND,
  470 µF cap; see HYBRID-INTEGRATION.md §2).
- [ ] ✅ Check: stock firmware built for the new board
  still boots and talks (voice loop from Phase 1),
  before adding any wake-word or servo code.

## Phase 4 — microWakeWord "Hey Chitti" swap 🔧

- [ ] Copy the provider from the StackChan reference
  (`malonestar/stackchan-mww`): `micro_wake_word.cc/.h`
  into `main/audio/wake_words/`; note the **GPLv3**
  licence (see HYBRID-INTEGRATION.md §3.5).
- [ ] Drop `hey_chitti.tflite` into
  `main/audio/wake_words/models/`; add it to `EMBED_FILES`
  in `main/CMakeLists.txt`; add `espressif/esp-tflite-micro`
  + `espressif/esp-micro-speech-features` to
  `main/idf_component.yml`.
- [ ] Add the `kModels[]` entry from the `.json`:
  id `chitti`, cutoff = `round(probability_cutoff × 255)`,
  sliding window / step / arena from the `.json`.
- [ ] Patch `main/audio/audio_service.cc` — the one upstream
  edit — to construct the microWakeWord provider instead
  of the ESP-SR one. **Expect the StackChan patch not to
  apply cleanly to v2.6.1; hand-port the intent.**
  Keep the stock wake path behind a Kconfig switch.
- [ ] Add a Kconfig switch for the provider selection.
- [ ] Build + flash over the UART USB port.
- [ ] ✅ Check: boot log names the microWakeWord model
  (not "Hi ESP" / "Ni hao Xiaozhi"); device still joins
  Wi-Fi and appears in the Console.
- [ ] ✅ Check: say "Hey Chitti" at 1 m — it wakes.
  Say "Hello Chitti" / "Hey Kitty" — it must **not** wake.
- [ ] ✅ Check (AFE/echo): let it answer a question, and
  check the reply itself does **not** re-wake it. If it
  does, see HYBRID-INTEGRATION.md §4.3 (keep AFE running
  and feed microWakeWord from AFE output, or mute wake
  detection while speaking).
- [ ] Tune the cutoff on-device (see HYBRID-INTEGRATION.md
  §3.4) until: ≥ 95% detection on the 74 real clips,
  0 false wakes on confusables, 0 false wakes in a 1-hour
  soak test. Change cutoff **or** retrain — never both.

## Phase 5 — Chitty face + head on XiaoZhi 🔧

- [ ] Map conversation states to XiaoZhi OLED emotions
  (`SetEmotion()` / `SetStatus()`): idle / listening /
  thinking / speaking / happy / error. Use the stock
  emotions first; custom Chitty face frames (assets.bin)
  only after the wake word works.
- [ ] Add local state-driven servo movement in the custom
  board: wake → centre + tilt up slightly; reply → nod
  once; idle → slow sway. Angle limits pan 30–150°,
  tilt 45–135°, slew-rate-limited moves.
- [ ] ✅ Check: face changes per state, head nods on reply,
  no board reboot when servos move. If it reboots, the
  power wiring is wrong — fix wiring, not code.
- [ ] (Optional, second) Add an MCP servo tool via
  `AddUserOnlyTools()` so the LLM can move the head on
  request ("Chitty, nod"). Copy the lamp-tool pattern
  (`self.lamp.turn_on` etc. on GPIO 18).

## Phase 6 — Decide: keep, retrain, or fall back

- [ ] 🔑 **If the hybrid works:** keep it. Record the
  pinned versions (firmware tag, IDF branch, model file
  + cutoff) in the repo. The direct Groq/OpenAI speaker
  project stays as the known-good voice baseline — do
  not delete it.
- [ ] 🔑 **If the model is weak** (misses / false wakes
  after cutoff tuning): retrain in Colab (pronunciation
  → confusables → threshold), then repeat Phase 4.
  Budget 1–2 retrains as normal.
- [ ] 🔑 **If the swap proves too hard:** fall back to
  Phase 1 as-is (stock wake word, XiaoZhi backend, Chitty
  persona in the Console). That is a working Chitty —
  it just answers to the stock wake word. Revisit the
  swap later; do not let it block having a talking robot.

## Steps that need Kiran (summary)

| Step | Needs from Kiran |
|---|---|
| Phase 0 persona + parts check | Confirm the persona wording; confirm the 5 V / 3 A supply is owned or to buy |
| Phase 1c account | Mobile number + SMS code; GitHub account `kirank1986` login + email code |
| Phase 1d Wi-Fi + binding | Phone to join `Xiaozhi-XXXX` + home Wi-Fi password; read/enter the 6-digit code |
| Phase 1e agent config | Choose the voice (preview the 6 options); approve the persona text |
| Phase 4 threshold test | Say "Hey Chitti" / confusables on the real board at 1 m / 3 m; report misses / false wakes |
| Phase 6 decision | Keep / retrain / fall back — Kiran's call after hearing it work |

Everything else (rewire, flash, toolchain, code, tuning)
is build work that does not need Kiran in the room — but
**no step in this checklist is executed here**: no account
was created, no device was registered, nothing was flashed.
