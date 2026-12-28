# Hybrid integration — "Hey Chitti" wake word + XiaoZhi backend

**Researched:** 2026-12-28. **Goal:** keep XiaoZhi's firmware and
portal backend, but wake on Kiran's own microWakeWord model
("Hey Chitti") instead of XiaoZhi's built-in wake word.
**Status:** plan only. Nothing is flashed, no code is written,
no model is integrated yet — the model itself is still training
in Colab (5,000-step quick run, 2026-12-28).

**What "hybrid" means, precisely:** the device runs XiaoZhi
firmware (`78/xiaozhi-esp32`), talks to `xiaozhi.me` for
ASR/LLM/TTS, and the *only* part replaced is the wake-word
engine on the device. Everything upstream of the wake (audio
capture, Opus, WebSocket, server pipeline) and downstream of
it (TTS playback, OLED, MCP) stays XiaoZhi.

## 1. The two wake engines — what is being swapped

| | XiaoZhi stock (what ships) | Kiran's model (what goes in) |
|---|---|---|
| Engine | ESP-SR: WakeNet (`wn9_*`) or MultiNet custom, with AFE (Audio Front End) | microWakeWord: streaming TFLite Micro CNN |
| Default phrase on S3 | `wn9_nihaoxiaozhi_tts` ("Ni hao Xiaozhi"), or a preset from menuconfig (e.g. "Hi ESP" `wn9_hiesp`) | "Hey Chitti" — trained on Kiran's voice |
| Runtime | ESP-SR, incl. AFE (AEC + VAD + wake in one pipeline) | TensorFlow Lite Micro + `esp-micro-speech-features` front-end |
| Model file | `srmodels.bin` in the `model` partition / `assets.bin` | `hey_chitti.tflite` (~60 KB, int8) + `hey_chitti.json` manifest |
| Feature front-end | ESP-SR AFE (proprietary) | 40 mel features / 10 ms window, 16 kHz mono, sliding window 5, step 10 ms |
| Decision | WakeNet probability, ESP-SR threshold | Streaming probability 0–1, cutoff from `.json` `micro.probability_cutoff` (× 255 → byte 0–255) |
| Kconfig | `USE_AFE_WAKE_WORD` (default on S3+PSRAM), `USE_ESP_WAKE_WORD`, `USE_CUSTOM_WAKE_WORD` (MultiNet), `WAKE_WORD_DISABLED` | No stock Kconfig — a new provider + Kconfig option must be added (see §3) |

**Do not confuse the stock "custom wake word" with
microWakeWord.** XiaoZhi's `USE_CUSTOM_WAKE_WORD` is ESP-SR
MultiNet (`mn6_en`/`mn7_en`), fed a pinyin string. It is a
different engine, it does not take a `.tflite`, and there is
no verified evidence it recognises English "hey chitti"
reliably. It is **not** the route for "Hey Chitti". The route
is the microWakeWord provider in §3.

## 2. Rewire first — the pin collision (do this before any code)

XiaoZhi's `bread-compact-wifi` pin map and Kiran's current
wiring are incompatible. Flashing the stock firmware onto the
current wiring will not work, and will look like a dead mic /
dead speaker. **Rewire to XiaoZhi's map, and move the servos.**

| Function | Kiran now (speaker project) | XiaoZhi `bread-compact-wifi` | Action |
|---|---|---|---|
| Mic WS | GPIO 18 | **GPIO 4** | Move |
| Mic SCK | GPIO 16 | **GPIO 5** | Move |
| Mic SD | GPIO 17 | **GPIO 6** | Move |
| Amp DIN | GPIO 21 | **GPIO 7** | Move |
| Amp BCLK | GPIO 19 (native USB D−) | **GPIO 15** | Move — this also **frees the native USB port** (19/20 no longer used for I2S) |
| Amp LRC | GPIO 20 (native USB D+) | **GPIO 16** | Move |
| Amp SD | GPIO 13 | (module default; leave SD/GAIN per module) | Check module: leave unconnected if the module's default is on, per the docs |
| OLED SDA | GPIO 8 | **GPIO 41** | Move |
| OLED SCL | GPIO 9 | **GPIO 42** | Move |
| Servo pan | GPIO 4 | — (mic WS now) | **Move servo off GPIO 4** |
| Servo tilt | GPIO 5 | — (mic SCK now) | **Move servo off GPIO 5** |
| Lamp LED | GPIO 48 (RGB) | GPIO 18 | XiaoZhi board has its own lamp on GPIO 18; Kiran's RGB LED is not wired in this design |

**New servo pins (proposal — verify at build time, not
tested):** GPIO 10 (pan) and GPIO 11 (tilt). Reasoning: both
are free in the `bread-compact-wifi` map (used pins are
0, 4, 5, 6, 7, 15, 16, 18, 39, 40, 41, 42), neither is a
strapping pin, flash/PSRAM pin, UART pin, or I2S/I2C pin,
and both support LEDC PWM. **Do not trust this blindly:**
before flashing the servo build, check the v2.6.1 board
config for `bread-compact-wifi` (`main/boards/bread-compact-wifi/config.h`
+ `config.json`) and confirm 10/11 are unassigned there.
If they are taken, the next candidates are GPIO 12/13/14 —
same check applies. GPIO 19/20 are free again after the
rewire (native USB), but do **not** use them for servos
until the USB-JTAG/flash behaviour with them loaded is
checked; keep them free for v1.

**Recommended approach — a custom board, not an edited
stock board:** copy `main/boards/bread-compact-wifi/` to
`main/boards/chitty-compact-wifi/` (same audio/display
config, servo pins added), register it via
`DECLARE_BOARD`, and select it in `menuconfig`. The
upstream docs say the same thing: "Never override an
existing board's config directly" and "Make a new board
instead of editing `bread-compact-wifi`". This keeps the
stock board buildable for testing and makes the Chitty
changes reviewable as one diff.

**Power rules are unchanged from the redesign:** 5 V / 3 A
supply minimum, servos on a separate 5 V rail (not the
board's 5V pin), common GND, 470 µF cap across the servo
rail, never power a servo from 3V3, mic/OLED on 3V3 only.
See `chitty-esp32-redesign/REDESIGN.md` §6.

## 3. The microWakeWord swap — the proven pattern

This swap has been done before on XiaoZhi firmware, and the
pattern is documented. The reference implementation is
`malonestar/stackchan-mww` (M5Stack StackChan factory
firmware, which is itself built on `xiaozhi-esp32`).
A second, independent pattern is `TaraTheStar/familiar`
(`CONFIG_USE_MICROWAKEWORD`, model flashed to an
`mww_model` partition). The steps below follow the
StackChan pattern because it is the most completely
documented; the `familiar` pattern is the fallback if the
StackChan patch does not apply cleanly to v2.6.1.

### 3.1 Files to add (new files, no upstream edits)

| File | Contents | Source |
|---|---|---|
| `main/audio/wake_words/micro_wake_word.cc` + `.h` | The provider. Takes mic audio, runs the streaming TFLM model, reports when the phrase is heard. Plugs into the same wake-word interface the firmware already has. | Recycled from ESPHome's `micro_wake_word` component (GPLv3 — see licence note below). StackChan's copy is the closest starting point; do not write this from scratch. |
| `main/audio/wake_words/models/hey_chitti.tflite` | Kiran's trained model (~60 KB, from Colab). | Colab training output (in progress 2026-12-28). |
| `main/audio/wake_words/models/hey_chitti.json` | Manifest: `micro.probability_cutoff`, `micro.sliding_window_size`, `micro.feature_step_size`, `micro.tensor_arena_size`, `wake_word`. | Same Colab output — keep the pair together. |

### 3.2 Files to change (small, named edits)

| File | Change |
|---|---|
| `main/audio/audio_service.cc` | **The one upstream edit.** Point the wake-word provider at microWakeWord instead of the built-in ESP-SR one. In the StackChan build this is the *only* edit to `xiaozhi-esp32` source. Expect it to be a few lines (provider selection in the wake-word init path), but **verify against v2.6.1** — the StackChan patch was written against an older XiaoZhi tree, and `audio_service.cc` has since been refactored (three tasks, `AudioInputTask`/`AudioOutputTask`/`OpusCodecTask`, `WakeWord` interface in `audio/wake_word.h`). If the patch does not apply, hand-port the intent: construct the microWakeWord provider where the AFE/ESP provider is constructed, and feed it from the same `AudioInputTask` path. |
| `main/CMakeLists.txt` | Compile the new provider; add `hey_chitti.tflite` to `EMBED_FILES` (the filename sets the symbol: `hey_chitti.tflite` → `_binary_hey_chitti_tflite_start`). |
| `main/idf_component.yml` | Add the two runtime deps: `espressif/esp-tflite-micro` and `espressif/esp-micro-speech-features` (names as in the StackChan README; verify the exact registry names at build time). **esp-sr stays** — the firmware still uses it for audio processing (AFE), even though it no longer does wake detection. |
| `main/audio/wake_words/micro_wake_word.h` (new) | Constants from the `.json`: `SLIDING_WINDOW_SIZE` (bundled models use 5), `features_step_size_` (10), `TENSOR_ARENA_SIZE` (provider over-allocates 65536; the model's value must fit under it). |
| `main/audio/wake_words/micro_wake_word.cc` (new) | `kModels[]` entry: id (NVS-safe slug, e.g. `chitti`), basename, data pointer (`_binary_hey_chitti_tflite_start`), cutoff = `round(probability_cutoff × 255)` (e.g. 0.81 → 207), phrase "Hey Chitti". Bump `kModelCount` if it is a separate constant. |
| `main/Kconfig.projbuild` (or board config) | A Kconfig switch to select the microWakeWord provider (and, ideally, to fall back to the stock AFE wake word). Do not delete the stock path in the same change — keep it behind the switch until microWakeWord is proven on the board. |
| `partitions.csv` (only if following the `familiar` pattern) | That pattern flashes the model to an `mww_model` partition instead of embedding it. Pick **one** delivery method (embed is simpler for v1; the partition is cleaner for swapping models later without rebuilding the app). Do not do both. |

### 3.3 The wake-word interface the provider must satisfy

From the XiaoZhi source structure (CLAUDE.md files, deepwiki
wake-word doc, checked 2026-12-28):

- Base interface in `main/audio/wake_word.h`, implementations
  in `main/audio/wake_words/{afe,esp,custom}_wake_word.cc`.
- Lifecycle: `EnableWakeWordDetection(true)` → if not
  initialised, `wake_word_->Initialize(codec_)` → `Start()`
  sets the `AS_EVENT_WAKE_WORD_RUNNING` bit.
- Feeding: `AudioInputTask` continuously feeds audio at
  **16 kHz** while that bit is set. The provider declares its
  chunk size via `GetFeedSize()` and receives audio through
  `Feed(std::vector<int16_t>&&)`.
- Detection fires the application's `WAKE_WORD_DETECTED`
  event, which starts the conversation flow (record → Opus →
  WebSocket). The microWakeWord provider must fire that same
  event — it must not invent its own conversation trigger.
- **Audio format match (verified compatible):** mic is
  16 kHz mono in both designs; microWakeWord wants 40 mel
  features / 10 ms, which is exactly what
  `esp-micro-speech-features` produces from that stream.
  No resampling is needed.

### 3.4 Threshold tuning

- Start from the `.json` cutoff: `cutoff_byte =
  round(probability_cutoff × 255)`.
- The StackChan author found the `.json` value conservative
  once tested on-device and tuned it up (e.g. shipped 217
  vs 207 from the `.json`). Treat the `.json` number as a
  starting point.
- Tune on the device, one variable at a time: if it misses
  real "Hey Chitti" calls, lower the cutoff; if it
  false-wakes on TV / "hey kitty" / "hello chitti", raise
  it. Change the cutoff **or** retrain — never both at once.
- Acceptance target (from the microWakeWord plan): ≥ 95%
  detection on the 74 real clips, 0 false wakes on the
  "Hello Chitti" confusables, 0 false wakes in a 1-hour
  soak test with normal house noise / TV.

### 3.5 Licence warning — read before copying code

- The StackChan microWakeWord provider is adapted from
  ESPHome's `micro_wake_word` component and is **GPLv3**.
  The StackChan repo is GPL-3.0 for that reason. XiaoZhi
  firmware itself is MIT.
- **Consequence:** if Kiran copies that provider code into
  his firmware, the resulting firmware (or at least that
  component) carries GPLv3 obligations — source must be
  available to anyone who receives the binary. For a
  personal, not-distributed device this is a non-issue in
  practice, but **do not distribute the firmware binary
  (or the `.tflite`) without including the GPLv3 source
  and attribution.** The runtime deps (`esp-tflite-micro`,
  `esp-micro-speech-features`, microWakeWord framework)
  are Apache-2.0.
- Alternative that avoids GPLv3: the standalone component
  `0xD34D/micro_wake_word_standalone` (from the
  microWakeWord plan, §5) or a from-scratch TFLM engine.
  That is more work and was not the StackChan path — decide
  at build time, and record the choice.

## 4. What breaks / what to watch — the honest list

1. **ESP-IDF version jump (biggest project risk).**
   XiaoZhi v2.6.1 needs ESP-IDF **6.0.1+ / release/v6.1**;
   Kiran's speaker project is on **5.4** and his host is
   Windows. The XiaoZhi build needs a new IDF install
   (VSCode ESP-IDF plugin, or the Windows installer), and
   the StackChan microWakeWord pattern was built with
   IDF 5.5.2+. Nothing from the IDF 5.4 speaker project
   (its `MALLOC_CAP_SIMD` shim, its sdkconfig, its
   component versions) carries over unexamined. Budget
   half a day for toolchain setup alone, on Windows.
2. **The StackChan patch may not apply to v2.6.1.**
   It was written against an older XiaoZhi tree.
   `audio_service.cc` and the wake-word interface have
   been refactored since. Expect to hand-port the intent,
   not `git apply` cleanly. The `familiar` project
   (`CONFIG_USE_MICROWAKEWORD`) is the second pattern to
   try if the first fails.
3. **AFE / echo cancellation is the open question.**
   Stock XiaoZhi runs wake detection inside the ESP-SR AFE
   pipeline, which also does AEC (so the mic does not hear
   the speaker's own replies). The microWakeWord provider
   replaces the wake *detection*, but the StackChan build
   keeps esp-sr "for audio processing". Whether AFE/AEC
   still runs correctly once the wake provider is swapped
   — and whether the speaker's own TTS re-triggers the
   wake word — is **not settled by the sources checked**.
   Test explicitly: say "Hey Chitti", let it answer, and
   check whether the reply itself re-wakes it. If it does,
   the fix is either to keep AFE running and feed
   microWakeWord from the AFE output (preferred), or to
   mute wake detection while speaking (simpler, loses
   barge-in). Decide from the test, not from theory.
4. **No fallback if the model fails to load.** The
   StackChan caveats say this plainly: the swap replaces
   the wake engine, it does not sit next to it. If the
   `.tflite` fails to load, the device still boots, joins
   Wi-Fi, and is reflashable — but it has no working voice.
   Keep the stock wake path behind a Kconfig switch (see
   §3.2) so a bad model is one rebuild away from a working
   device, not a debugging session.
5. **Pin rework is real work, not a footnote.** Every audio
   and display wire moves (§2), and the servos move too.
   A single wire one pin out looks exactly like a dead
   board. Photograph the wiring before and after, and test
   mic → speaker → OLED in that order before testing the
   wake word.
6. **The 400-point breadboard is now tighter.** XiaoZhi's
   own guide uses *two* interlocking 400-point boards with
   the DevKitC-1 in the middle. Kiran has one 400-point
   board and said "stick to this first". With mic + amp +
   OLED + 2 servos on XiaoZhi pins, expect it to be cramped;
   the ₹69 MB102 830-point board is the known fallback.
7. **Voice data goes to a third party.** Same as §2 of
   BACKEND-PLAN.md: recordings go to xiaozhi.me / tenclass.
   The Groq/OpenAI direct design sent audio to Groq
   instead — different third party, same class of issue.
   Kiran has not objected to either; note it once and move on.
8. **Model quality is still the long pole.** The Colab
   model is a 5,000-step quick run. If it misses Kiran's
   voice or false-wakes, no amount of firmware work fixes
   it — the fix is retraining (pronunciation, confusables,
   threshold), as in the microWakeWord plan §3/§6.

## 5. OLED face + servo head on XiaoZhi firmware

XiaoZhi already has display and MCP machinery that covers
most of Chitty's face/head needs — but not in the exact form
the redesign planned. Map it, do not re-invent it:

### OLED face — mostly native

- XiaoZhi's display abstraction (`main/display/display.h`):
  `OledDisplay` (SSD1306/SH1106 I2C), `LcdDisplay`,
  `LvglDisplay` (LVGL, emoji/GIF/JPEG), `EmoteDisplay`
  (animation-based expressions). Methods: `SetStatus()`,
  `SetEmotion()`, `SetChatMessage()`, `ShowNotification()`.
- The `bread-compact-wifi-128x64` board already drives the
  SSD1306 and shows status / emotion / chat text. **Chitty's
  face is therefore a configuration + assets job, not a
  driver job:** map each conversation state to an emotion
  (idle / listening / thinking / speaking / happy / error)
  via `SetEmotion()`, and use `SetChatMessage()` for the
  reply text.
- The custom eye/mouth frames from the redesign
  (`face.c`, blink timers, mouth sync from audio RMS) do
  **not** exist in XiaoZhi as-is. To keep them, they must
  be added as a custom display implementation or as an
  `EmoteDisplay` asset set (XiaoZhi has an assets system:
  wake word, fonts, emoji, chat background are packed into
  `assets.bin` in the `assets` partition, built with
  `xiaozhi-assets-generator` or `scripts/spiffs_assets/build.py`).
  **Recommendation for v1:** use the stock OLED emotions
  first and prove the voice loop; add custom Chitty face
  frames only after the wake word works. A working voice
  with a stock face beats a custom face with no voice.

### Servo head — two different mechanisms, do not confuse them

| Mechanism | What it does | Chitty use |
|---|---|---|
| **Device-side MCP tools** (`main/mcp_server.cc`, `AddCommonTools()` registers volume, LED, **servo**, GPIO tools; board-specific tools via `AddUserOnlyTools()`) | The **cloud LLM** can call a tool by name (e.g. a servo tool) mid-conversation, and the device executes it. The bread board already registers an LED "lamp" on GPIO 18 as three MCP tools (`self.lamp.turn_on` / `turn_off` / `get_state`) — that is the pattern to copy for servos. | LLM-initiated movement: "Chitty, nod" → LLM calls the servo tool → head nods. This is **not** automatic head movement on wake/reply. |
| **Local state-driven movement** (new code in the custom board file / `Application` state callbacks) | Code on the device moves the servos when the conversation state changes (wake → centre, reply → nod once, idle → slow sway), exactly as in the redesign's `servo.c` / `chitty_set_state()`. | This is what makes Chitty feel alive without being asked. It is **new code** — XiaoZhi does not do it out of the box. Add it in the custom board (`chitty-compact-wifi`) as a small LEDC PWM module, reusing the redesign's angle limits (pan 30–150°, tilt 45–135°, slew-rate-limited moves) and power rules. |

- **Both can coexist:** local code for the automatic
  nod/sway, MCP tools for LLM-requested movement. Do the
  local code first (it is what the user sees every turn);
  add the MCP servo tool second (it is what lets the LLM
  move the head on request).
- Servo power rules are unchanged (§2 / redesign §6):
  separate 5 V rail, common GND, 470 µF cap, never from
  3V3, never drive to 0°/180°.

### What the redesign's CODE-PLAN becomes

- `face.c` / `servo.c` / `chitty.c` from the redesign are
  **not** copied into the XiaoZhi tree as-is. Their *logic*
  (state → face, state → head, angle limits, slew limiting)
  is re-implemented against XiaoZhi's `Display` and `McpServer`
  APIs, inside the custom board directory.
- The speaker project's `stt_client` / `llm_client` /
  `tts_client` / `wifi` / `vad` modules are **not reused** —
  XiaoZhi replaces them wholesale (server-side ASR/LLM/TTS
  over WebSocket). Do not try to merge the two firmware
  projects; the XiaoZhi tree is the base, and the Chitty
  features are additions to it.
- The Chitty system prompt lives in the **Console**, not in
  firmware (see BACKEND-PLAN.md §3).

## 6. Fallback — XiaoZhi as-is (do this first, always)

If the microWakeWord swap proves too hard, or while it is
being worked on, the simplest working version is:

1. Rewire to the `bread-compact-wifi-128x64` pin map (§2).
2. Flash the **prebuilt** firmware from the v2.6.1 release
   (or the Console's Firmware Builder) — no local toolchain
   needed for this step.
3. Provision Wi-Fi (hotspot `Xiaozhi-XXXX` →
   http://192.168.4.1), register at xiaozhi.me, do GitHub
   verification, bind with the 6-digit code.
4. Set the agent in the Console: language English, model
   DeepSeek V4 or Qwen 3.6, voice of choice, persona =
   Chitty prompt, memory off.
5. Wake with the **stock wake word** ("Ni hao Xiaozhi" /
   the preset chosen in the Firmware Builder, e.g. "Hi ESP")
   and hold a conversation. OLED emotions work as-is.
6. Servos: leave unwired for this step, or wire them and
   drive them only via an MCP tool later. Do not block the
   voice test on servos.

**This fallback is also the correct Phase 1 of the hybrid
plan** (see SETUP-CHECKLIST.md). It proves the backend,
the wiring, the account, and the persona before a single
line of wake-word code is touched. If Phase 1 fails, the
problem is wiring/account/backend — not the model — and
that is exactly what you want to know first.

## 7. Effort estimate

| Path | Effort (spread over days, not one sitting) |
|---|---|
| **As-is XiaoZhi** (fallback / Phase 1) | **~0.5–1 day.** Rewire (~1 h), flash prebuilt firmware (~30 min), account + GitHub verification + binding (~30 min, plus SMS), Console persona (~15 min), first conversation + troubleshooting (~1–2 h). No toolchain install needed if the prebuilt firmware / Firmware Builder is used. |
| **Hybrid** (as-is + microWakeWord swap + Chitty face/head) | **~2–4 days spread over a week**, on top of Phase 1. ESP-IDF 6.1 toolchain on Windows (~0.5 day), custom board `chitty-compact-wifi` (~0.5 day), microWakeWord provider port + patch (§3) (~1 day), threshold tuning + AFE/echo test (§4.3) (~0.5–1 day), Chitty face mapping + local servo movement (§5) (~0.5 day), plus 1–2 model retrains if the quick-run model is weak. |
| **Single hardest step** | **The microWakeWord provider port + its interaction with AFE/AEC** — not the model, not the wiring. It is the one step with no guaranteed clean patch (StackChan's patch is against an older tree), the one step where a wrong move silences the device with no fallback unless the stock path is kept, and the one step where echo cancellation may regress. Everything else in the hybrid is mechanical (rewire, flash, configure). |

## Sources (checked 2026-12-28)

- https://github.com/78/xiaozhi-esp32 — README, releases
  v2.6.1, `main/audio/audio_service.*`,
  `main/audio/wake_words/{afe,esp,custom}_wake_word.cc`,
  `main/mcp_server.cc`, `main/boards/bread-compact-wifi/`,
  `docs/custom-board.md`, `docs/mcp-protocol.md`
- https://github.com/malonestar/stackchan-mww — README
  (microWakeWord provider, `audio_service.cc` patch,
  `EMBED_FILES`, `idf_component.yml`, cutoff × 255,
  GPLv3 licence note, caveats)
- https://tarathestar.github.io/familiar/quickstart.html —
  `CONFIG_USE_MICROWAKEWORD`, `mww_model` partition,
  WakeNet preset list
- https://xiaozhi.dev/en/docs/development/assets-customization/
  — `assets.bin`, WakeNet/MultiNet custom wake words,
  `scripts/spiffs_assets/build.py`
- https://docs.xiaozhi.me/en/hardware/breadboard-esp32-s3.html
  — v2.6.0 pin map
- DeepWiki "Wake Word Detection" (xiaozhi-esp32) —
  `WakeWord` interface, `GetFeedSize`/`Feed`, AFE/ESP/
  Custom schemes
- `~/workspace/proactivity/chitty-esp32-redesign/REDESIGN.md`
  + `CODE-PLAN.md` + `WIRING.md` — Chitty pins, power,
  face/servo design (source of the servo/power rules here)
- `~/workspace/proactivity/chitty-microwakeword/DIY-PLAN.md`
  — model format, cutoff, training, acceptance targets
