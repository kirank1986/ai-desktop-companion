# Future v2 note: ESP32-S3 split (NOT used in v1)

v1 is Pi-only on purpose (see README "Design decision"). This note exists
so a future upgrade doesn't have to re-derive the protocol.

## When an ESP32-S3 would earn its place

- Always-on wake-word while the Pi sleeps (deep-sleep + mic).
- Sub-millisecond servo jitter for fast head tracking.
- A second display or sensor bus the Pi is too busy for.

None of those are v1 requirements, so no ESP32 is in the build.

## Suggested split if v2 happens

- ESP32-S3 owns: 2x SG90 servos (LEDC PWM), SSD1306 face, wake-word mic.
- Pi Zero 2 W owns: STT, LLM, TTS, camera face-follow decisions.
- Link: UART 115200 baud, 3.3 V, Pi GPIO 14 (TX) <-> ESP32 RX,
  Pi GPIO 15 (RX) <-> ESP32 TX, common GND. No level shifting (both
  3.3 V logic).

## Serial protocol (line-based, `\n` terminated, from Pi to ESP32)

| Command | Meaning |
|---|---|
| `LOOK <pan> <tilt>` | Head to pan/tilt degrees (clamped on the ESP32 too) |
| `HAPPY` / `IDLE` / `LISTENING` / `SPEAKING` / `THINKING` / `SLEEPING` | Face expression |
| `NOD` / `SHAKE` | Gesture |
| `CENTER` | Head to 0, -8 |
| `PING` | ESP32 replies `PONG` |

ESP32 replies `OK <command>` or `ERR <reason>`. Keep commands short;
the Pi sends at most ~10 per second (face-follow rate).
