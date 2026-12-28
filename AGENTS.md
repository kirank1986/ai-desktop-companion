# AGENTS.md — Chitty, desktop companion AI robot

Read this before changing anything in this repo. It is the project contract
for any coding agent (OpenCode, Claude Code, Muse, etc.) working here.

## What Chitty is
- Compact desk robot, about 10 x 10 x 10 cm, no wheels. Head pan/tilt with
  2x SG90 servos; OLED face; camera is a later add-on, NOT in v1.
- Brain: Raspberry Pi Zero 2 W (quad-core 1 GHz, 512 MB RAM). Do NOT switch
  to a Pi 5 or any other board — the owner stays with the Pi Zero 2 W.
- Real voice AI, in conversation — not pre-recorded replies:
  wake word "Hey Chitty" → Vosk STT (offline) → Groq LLM (default, free
  tier, ~0.5 s reply; Gemini as fallback) → Piper TTS (offline).
  Audio never leaves the Pi; only transcribed text goes to the LLM.
- Face: SSD1306 OLED 0.96", 128x64, I2C — blinking eyes, listening /
  speaking / happy expressions.
- Sound: MAX98357 I2S amp + 28 mm 3 W 4 ohm speaker, USB desktop mic.

## Hard rules
- **Breadboard first.** Build and test the Pi Zero 2 W, OLED, servos,
  MAX98357 amp, mic and voice pipeline on a breadboard. Order the HAT PCB
  only after "Hey Chitty" works reliably. Do not order the PCB, the
  Pi Camera Module 3, or any hardware on the owner's behalf.
- **v1 has no camera.** Camera is off by default (lite mode on). Keep the
  camera code as a later add-on only; do not enable it in v1, do not add it
  to the v1 shopping list or build.
- **Wiring only, no soldering.** The owner assembles by wiring only.
  Peripherals must be header / JST / screw-terminal plug-in. Never propose
  a change that requires the owner to solder.
- **Lite mode on the Pi Zero 2 W.** Full mode uses ~300 MB RAM, lite /
  voice-only mode ~120 MB. Prefer streaming Vosk STT and cached models.
  Whisper is refused by default — do not re-enable it without asking.
- **No lag is the goal.** Keep the voice path fast; do not add heavy
  models, blocking calls, or features that slow wake-word → reply.
- **Never commit secrets.** No API keys, Groq/Gemini keys, SIM profiles,
  or personal data in the repo. Use env vars / local config files that are
  gitignored.
- **Keep the owner in the loop on hardware changes.** Do not change the
  HAT PCB, pin assignments, or wiring without flagging it clearly — the
  owner does not know KiCad and wants the final PCB, not a draft.

## Code and tests
- Python, pytest. Run the full test suite and the per-module check scripts
  before finishing any change; do not report a change as done until tests
  pass. Real-hardware verification is still pending — mock-mode passes do
  not prove the hardware works; say so when that is the case.
- Keep changes small, focused, and backwards-compatible with the v1
  breadboard build. Do not reformat unrelated code.
- Use the `plan` agent (read-only) to explore first when a task is unclear;
  use `build` only for the agreed change, and review its diff before
  committing or pushing.

## Costs / shopping (reference only — never order)
- v1 breadboard build without camera: about ₹5,900. With Camera Module 3
  (about ₹3,299) + CSI cable: about ₹9,250. HAT build: about ₹9,700 plus
  assembly; HAT PCB about ₹576 each.
- Pi Zero 2 W WH target price: up to about ₹2,700. Do not pay ₹5,000+ for
  a Zero 2 W.

## Repo layout
- Pi code, OLED face, camera-follow (later), tests, HAT PCB files
  (`pcb/gerbers/`), 3D-printable housing (OpenSCAD, PLA, 100 x 100 x 109 mm),
  and `SHOPPING_LIST.md`. Binary files (schematic/layout PDFs, STLs) are
  not pushed — they stay local.
