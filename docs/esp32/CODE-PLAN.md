# Chitty on ESP32-S3 — Code Plan

Date: 2026-12-28. Plan only — **do not rewrite the firmware yet**.
This plan adapts the existing, build-verified ESP32 smart-speaker project
into Chitty firmware in this repo.
That project is the base: wake-word-only, no buttons, INMP441 →
Groq Whisper STT → Groq LLM → OpenAI TTS → MAX98357A, verified
with real ESP-IDF v5.4 on 2026-12-28 (WakeNet binary 0x114840,
64% free in the 3 MB app partition; host tests PASS).

Target: `firmware/` in this repo (`kirank1986/ai-desktop-companion`).
The smart-speaker project stays as the known-good voice baseline in
its own repo; this plan copies and adapts it, it does not overwrite it.
The firmware code is not in this repo yet — this plan is the first step.

## 1. What already exists — reuse as-is

From the smart-speaker project's `main/`, copy unchanged (then adjust
only where §4 says so):

| File | What it does | Chitty change |
| --- | --- | --- |
| `main.c` | app_main + conversation loop (idle → wake → record → STT → LLM → TTS → idle) | Add face + servo hooks at each state change (§2); add Chitty system prompt (§3) |
| `wake_word.c/.h` | ESP-SR WakeNet ("Hi ESP" placeholder) or energy onset | No change — placeholder stays until a real "Hey Chitti" model exists |
| `audio_in.c/.h` | INMP441 I2S0 RX, 16 kHz mono | No change |
| `audio_out.c/.h` | MAX98357A I2S1 TX, 24 kHz WAV playback | No change |
| `stt_client.c/.h` | Groq Whisper transcription | No change |
| `llm_client.c/.h` | Groq chat completions, 4-turn history | System prompt only (§3) |
| `tts_client.c/.h` | OpenAI TTS, WAV → speaker | No change (voice `alloy` is the default; a friendlier voice can be tried later in menuconfig) |
| `vad.c/.h`, `wav.c/.h`, `llm_parse.c/.h`, `preroll.c/.h` | VAD, WAV, JSON parsing, 1 s pre-roll | No change |
| `wifi.c/.h` | Wi-Fi STA connect with retry | No change |
| `state_machine.c/.h` | IDLE/LISTENING/THINKING/SPEAKING/MUTED/ERROR + LED | Extend: each `state_machine_set()` also notifies face + head (§2). Keep the LED behaviour |
| `led.c/.h` | On-board RGB LED, GPIO 48 (or 38 on v1.1 boards) | No change — LED stays as the second status indicator |
| `config.h` | Pins, sample rates, limits | Add servo pins + face config (§4) |
| `Kconfig.projbuild` | Wi-Fi, keys, model, prompt, wake engine | Add Chitty prompt default + servo enable (§4) |
| `partitions.csv`, `sdkconfig.defaults`, `CMakeLists.txt` | 3 MB app + 1 MB model partition, PSRAM, IDF 5.4 `MALLOC_CAP_SIMD` shim | Copy as-is; keep the shim until IDF 5.5+ |
| `tools/preflight.sh`, `tools/run_host_test.sh`, `tools/host_test.c` | Preflight + host tests | Extend preflight to check face/servo config (§6) |

## 2. State machine — add face + head to every state

The speaker's state machine already drives the LED. Chitty adds
two more outputs to the same state change, so face, head and LED
can never disagree. The rule: **one function, `chitty_set_state()`,
is the only place that changes state** — it calls
`state_machine_set()`, then `face_show(state)`, then
`head_on_state(state)`.

| State | LED (existing) | OLED face (new) | Head servos (new) |
| --- | --- | --- | --- |
| IDLE | dim blue | Sleepy eyes, slow blink every ~4 s | Slow idle sway: pan ±10° around centre, 1 full sweep per ~8 s; tilt centred |
| LISTENING | green | Wide eyes, small "listening" mouth | Turn toward sound — see §5 for the honest limit; default: centre + slight tilt up, hold still while recording |
| THINKING | amber | Thinking: eyes up, 3 dots animating (1 frame per 300 ms) | Still, centred — do not move while waiting on the network |
| SPEAKING | white | Speaking mouth: open/close in sync with audio chunks (see §5) | Nod once at the start of the reply (tilt down 15°, back, ~400 ms), then still |
| ERROR | red | X eyes, flat mouth, 1.5 s | Still, centred |
| MUTED | off | (no trigger in v1 — no mute button; a voice "mute" command is a later addition, not in this plan) | — |

Face and head updates must never block the audio path: face
drawing runs on its own FreeRTOS task (or from the main loop
between audio chunks), servo PWM is hardware LEDC — the code
only sets a target angle, the hardware holds it.

## 3. Chitty's personality — the LLM system prompt

The speaker's default prompt is: "You are a helpful smart
speaker. Answer briefly, in one or two short sentences, in plain
spoken language."

Chitty's prompt (set in menuconfig,
`SMART_SPEAKER_SYSTEM_PROMPT`, or a new `CHITTY_SYSTEM_PROMPT`
— see §4) should be:

> "You are Chitty, a small friendly desktop robot companion.
> You live on Kiran's desk. Answer briefly, in one or two short
> spoken sentences, in plain language. Be warm and a little
> playful, but never silly. If you don't know something, say so
> plainly. Never claim to be a human. Keep answers short enough
> to speak aloud."

Notes:

- Keep `LLM_MAX_TOKENS` at 256 (existing `config.h`) — long
  answers are boring to listen to and cost more TTS time.
- Keep `LLM_HISTORY_TURNS` at 4 — Chitty remembers the last
  few turns, so "and tomorrow?" works.
- The Pi repo (`kirank1986/ai-desktop-companion`) has Chitty's
  earlier prompt/behaviour notes — read them when writing the
  final prompt, don't invent a new character from scratch.
- Voice: OpenAI `tts-1` / `alloy` is the current default. A
  warmer voice can be tried later by changing
  `CONFIG_SMART_SPEAKER_TTS_VOICE` in menuconfig — no code
  change needed.

## 4. New files / modules

New code is kept in separate modules so the speaker baseline
stays readable. Estimated sizes are small — face + servos are
a few hundred lines, not a rewrite.

### New: `main/face.c`, `main/face.h`

- SSD1306 I2C driver (use the `espressif/ssd1306` managed
  component, or a minimal I2C driver in-repo — decide at build
  time; the managed component is preferred, it is the same
  pattern as `led_strip` in the speaker project).
- I2C bus: SDA GPIO 8, SCL GPIO 9 (already reserved in
  `config.h`), 400 kHz, 128×64.
- API (sketch):
  ```c
  void face_init(void);                 /* I2C + display init, splash */
  void face_show(spk_state_t state);    /* pick the frame set for a state */
  void face_tick(void);                 /* called every ~100 ms: blink timer,
                                           thinking-dots animation, mouth sync */
  void face_set_mouth_open(bool open);  /* driven by audio_out while speaking */
  ```
- Frames: draw each expression as a small bitmap / shape list
  in code (eyes as rounded rectangles/circles, mouth as lines).
  No image files — the ESP32 has no filesystem for them in v1.
  Expressions: `idle` (sleepy, blink), `listening` (wide eyes),
  `thinking` (eyes up + dots), `speaking` (mouth open/close),
  `happy` (happy eyes + smile, shown for ~2 s after a joke /
  compliment — triggered by LLM output containing a marker,
  or simply after every successful reply; decide at build time,
  default: after every reply), `error` (X eyes).
- Blink: a FreeRTOS software timer, not a busy loop — blink
  every ~4 s in IDLE, never while LISTENING (it looks like
  not paying attention).

### New: `main/servo.c`, `main/servo.h`

- LEDC PWM, 50 Hz, 14-bit duty (or 16-bit — decide at build
  time; 14-bit is plenty for SG90).
- API (sketch):
  ```c
  void servo_init(void);                /* LEDC on GPIO4 (pan), GPIO5 (tilt) */
  void servo_set_angle(int servo, int degrees);  /* 0-180, clamped */
  void servo_move_smooth(int servo, int target_deg, int ms);
      /* slew-rate-limited move: step ~2° per 20 ms, so the head
         glides instead of snapping — and so stall current stays
         low (see REDESIGN.md §6) */
  void servo_centre(void);              /* pan 90°, tilt 90° */
  void servo_idle_sway_tick(void);      /* called every ~100 ms in IDLE */
  void servo_nod(void);                 /* tilt down 15° and back, ~400 ms */
  ```
- Angle limits in code, not just in the mount: pan 30°–150°,
  tilt 45°–135°. Never drive a servo to 0° or 180° — that is
  where they stall and draw ~650 mA each.
- SG90 pulse widths: 500 µs = 0°, 1500 µs = 90°,
  2500 µs = 180° (standard SG90). Calibrate the centre on the
  real build — cheap servos vary by ±5°.
- Servos are powered from the separate 5 V rail (REDESIGN.md
  §6), not from the board. The code must never assume the
  servos are powered when the board is — `servo_init()` must
  tolerate a servo that does not move, and must not block boot.

### New: `main/chitty.c`, `main/chitty.h` (thin glue, optional)

- `chitty_set_state(spk_state_t)` — the single state-change
  entry point (§2). If this file feels like overkill, put the
  same three calls directly in `main.c`'s `handle_utterance()`
  and the wake path — but keep them together, not scattered.
- Holds the Chitty system prompt default and the face/servo
  enable flags.

### Modified: `main/config.h`

```c
/* --- Servos (Chitty head) — LEDC PWM, 50 Hz --- */
#define SERVO_PAN_GPIO     4    /* SG90 pan, head left/right */
#define SERVO_TILT_GPIO    5    /* SG90 tilt, head up/down (nod) */
#define SERVO_PWM_FREQ_HZ  50
#define SERVO_PAN_MIN_DEG  30
#define SERVO_PAN_MAX_DEG  150
#define SERVO_TILT_MIN_DEG 45
#define SERVO_TILT_MAX_DEG 135
#define SERVO_CENTRE_DEG   90

/* --- OLED face (was "optional, not fitted" — now fitted) --- */
#define OLED_SDA_GPIO      8    /* already in config.h — verify on first build */
#define OLED_SCL_GPIO      9
#define OLED_I2C_FREQ_HZ   400000
```

### Modified: `main/Kconfig.projbuild`

- Change the system-prompt default to the Chitty prompt (§3).
- Add:
  ```
  config CHITTY_FACE_ENABLE
      bool "OLED face (SSD1306)"
      default y
  config CHITTY_SERVO_ENABLE
      bool "Servo head (pan/tilt)"
      default y
  ```
  Both default on, but either can be turned off in menuconfig
  so a face-only or voice-only build can be tested without
  rewiring.
- Add `espressif/ssd1306` (or chosen driver) to
  `main/idf_component.yml`, same pattern as `led_strip`.

### Modified: `main/main.c`

- Call `face_init()` + `servo_init()` after `led_init()` /
  `state_machine_init()` in `app_main()`, before Wi-Fi connect
  (so the face shows a boot/splash frame while Wi-Fi connects).
- Route every state change through `chitty_set_state()`.
- While SPEAKING, drive the mouth: `audio_out` already plays
  WAV in chunks — call `face_set_mouth_open()` per chunk based
  on chunk RMS (loud chunk = mouth open). This is a simple
  approximation, not lip-sync.
- No change to the wake/record/STT/LLM/TTS flow itself.

### Modified: `main/CMakeLists.txt`

- Add `face.c`, `servo.c`, (`chitty.c`) to `SRCS`, and the
  SSD1306 component requirement if a managed component is used.
- Nothing else — the IDF 5.4 `MALLOC_CAP_SIMD` shim stays.

## 5. Head movement — what it can and cannot do

Be honest about "look toward sound":

- **There is one microphone (INMP441, mono).** One mic cannot
  tell left from right. True sound-source localisation needs
  two mics and is NOT in this plan.
- **What Chitty can do in v1:** on wake, centre the head and
  tilt up slightly (the "I'm listening" pose); while listening,
  hold still; on reply, nod once. In IDLE, slow sway. That reads
  as alive and attentive, and it is all real.
- **What would be needed for real look-toward-sound:** a
  second INMP441 (I2S0 stereo, L/R pins) + time-delay
  estimation in code, or a camera + face detection later.
  Both are future work, not v1 — do not promise them now.
- **Mouth sync:** open/close from audio chunk RMS (§4). It
  will look like talking, not like accurate lip-sync. That is
  the right scope for v1.

## 6. Build / test order (do this in order, do not skip)

1. **Copy the speaker project** to `firmware/` in
   this repo. Verify it still builds clean with
   ESP-IDF v5.4 (`idf.py build`, expect the same 0x114840-ish
   binary, zero warnings). Do not change code yet.
2. **Face first, alone.** Add `face.c` + SSD1306 component,
   wire OLED on GPIO8/9, flash, confirm the display answers
   and shows the IDLE frame. If the OLED does not answer on
   8/9, move to GPIO10/11 and update `config.h` — this is the
   known unproven pin choice (REDESIGN.md §4).
3. **Servos second, alone.** Add `servo.c`, wire pan/tilt on
   GPIO4/5 with the separate 5 V rail + 470 µF cap, flash,
   confirm centre → pan → tilt → nod, with no board reboot.
   If the board reboots when a servo moves, the power wiring
   is wrong (REDESIGN.md §6) — fix wiring, not code.
4. **Voice + face + head together.** Wire mic + amp + speaker
   (WIRING.md), set Wi-Fi + Groq + OpenAI keys in menuconfig,
   flash over the UART USB port, say "Hi ESP" (placeholder),
   and check the full loop: face changes per state, head nods
   on reply, answer plays. Log the first real conversation.
5. **Personality pass.** Tune the system prompt (§3) and the
   TTS voice in menuconfig after hearing Chitty speak — not
   before.
6. **Host tests + preflight.** Extend `tools/host_test.c`
   with the pure-C face-frame logic if any, and extend
   `tools/preflight.sh` to check the face/servo menuconfig
   flags. Keep the speaker's host tests passing.

## 7. Repo, docs and AGENTS.md

- This repo's `AGENTS.md` is the ESP32-S3 project contract
  (rewritten 2026-12-28 when the Pi version was removed):
  ESP32-S3 only, C/ESP-IDF, breadboard first, v1 no camera,
  no buttons, wake model in `models/`, no secrets in source,
  run `tools/preflight.sh` + host tests before finishing.
- Keep `docs/wake-word-hey-chitti.md` — copy it into
  `firmware/docs/` so the wake-word story travels with
  the project.
- The Pi Zero restock watch (daily 10am) can stop — the
  board is no longer needed. Say so explicitly when reporting
  this redesign, so the watch is not left running by accident.

## 8. What this plan deliberately does NOT include

- No camera, no face-follow, no second mic / sound localisation.
- No on-device STT/TTS (not possible on this chip in v1).
- No local timers/alarms, no home-automation actions.
- No new PCB design (breadboard only until it works).
- No "Hey Chitti" WakeNet model — a microWakeWord model exists in
  `models/` instead (trained 2026-12-28); integrating it is the
  wake-word step in §6, and it replaces WakeNet, it does not plug
  into it.
- No rewrite of the speaker firmware — adaptation only.
