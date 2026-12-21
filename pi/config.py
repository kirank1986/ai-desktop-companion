"""All tunables for the desktop companion robot, in one place.

Copy ``.env.example`` to ``.env`` (or export the variables) for secrets.
No API key is ever written in this file.
"""

import os

# ---------------------------------------------------------------------------
# LLM brain — see README "Brain modes" for the full explanation.
#   "cloud" : OpenAI-compatible chat API (default — smart, needs internet)
#   "local" : llama.cpp server on your LAN (Pi 5 / Jetson / PC — NOT the
#             Pi Zero 2 W itself; it cannot hold a smart LLM, see README)
#   "rules" : rule-based fallback only (no network, no key)
# The brain falls back automatically: cloud (Groq) -> cloud-fallback
# (Gemini) -> local (if configured) -> rules.
# ---------------------------------------------------------------------------
LLM_MODE = os.environ.get("COMPANION_LLM_MODE", "cloud")

# Cloud LLM (OpenAI-compatible chat-completions endpoint). Default is
# Groq — fastest free tier (~0.5 s per turn) with model
# llama-3.3-70b-versatile. Any provider that speaks this format works:
# OpenAI, Groq, OpenRouter, Gemini-compat.
LLM_BASE_URL = os.environ.get(
    "COMPANION_LLM_BASE_URL", "https://api.groq.com/openai/v1"
)
LLM_MODEL = os.environ.get("COMPANION_LLM_MODEL", "llama-3.3-70b-versatile")
LLM_API_KEY = os.environ.get("COMPANION_LLM_API_KEY", "")  # never hardcode

# Fallback cloud LLM, tried when the primary cloud call fails.
# Default is Google Gemini (free tier) via its OpenAI-compatible
# endpoint. Needs its own key (COMPANION_LLM_FALLBACK_API_KEY); if
# unset, the fallback step is skipped and the chain goes to local/rules.
LLM_FALLBACK_BASE_URL = os.environ.get(
    "COMPANION_LLM_FALLBACK_BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai/",
)
LLM_FALLBACK_MODEL = os.environ.get(
    "COMPANION_LLM_FALLBACK_MODEL", "gemini-2.0-flash"
)
LLM_FALLBACK_API_KEY = os.environ.get("COMPANION_LLM_FALLBACK_API_KEY", "")
LLM_TIMEOUT_S = float(os.environ.get("COMPANION_LLM_TIMEOUT_S", "15"))
LLM_MAX_TOKENS = int(os.environ.get("COMPANION_LLM_MAX_TOKENS", "220"))
LLM_TEMPERATURE = float(os.environ.get("COMPANION_LLM_TEMPERATURE", "0.7"))

# Local LLM: base URL of a llama.cpp server (e.g. http://192.168.1.20:8080)
# running on a bigger machine on your LAN. Leave empty to skip local mode.
LLM_LOCAL_BASE_URL = os.environ.get("COMPANION_LLM_LOCAL_BASE_URL", "")
LLM_LOCAL_MODEL = os.environ.get("COMPANION_LLM_LOCAL_MODEL", "local-model")

# Conversation memory: how many past turns the LLM sees (each turn is one
# user message + one reply). Keeps follow-ups working ("what about
# tomorrow?") while bounding token cost AND RAM: 6 turns = 12 short
# messages, ~2-3 KB of text. 8 turns was the old default; 6 is enough
# for a desk chat and keeps the request payload small on a slow link.
MAX_HISTORY_TURNS = int(os.environ.get("COMPANION_MAX_HISTORY_TURNS", "6"))

# System prompt — the robot's personality. Short replies: it speaks them
# aloud, so long answers are painful to listen to.
SYSTEM_PROMPT = (
    "You are Chitty, a small friendly desktop companion robot. "
    "You speak in short, warm, plain sentences — usually one or two, "
    "never more than three — because your answers are spoken aloud. "
    "You live on a desk, you have blinking eyes on a small screen, "
    "and you can turn your head to look at people. "
    "If you do not know something, say so briefly instead of inventing it."
)

# ---------------------------------------------------------------------------
# Voice
# ---------------------------------------------------------------------------
WAKE_WORD = os.environ.get("COMPANION_WAKE_WORD", "hey chitty")
# STT engine: "vosk" (default, fast on Pi Zero) or "whisper" (tiny model,
# more accurate but ~10s+ per utterance on this board).
STT_ENGINE = os.environ.get("COMPANION_STT_ENGINE", "vosk")
VOSK_MODEL_DIR = os.environ.get(
    "COMPANION_VOSK_MODEL_DIR", os.path.expanduser("~/vosk-model-small-en-in-0.4")
)
WHISPER_MODEL = os.environ.get("COMPANION_WHISPER_MODEL", "tiny")
# TTS engine: "piper" (default, natural) with "espeak" fallback.
TTS_ENGINE = os.environ.get("COMPANION_TTS_ENGINE", "piper")
PIPER_VOICE = os.environ.get(
    "COMPANION_PIPER_VOICE", os.path.expanduser("~/piper/en_US-lessac-medium.onnx")
)
PIPER_BINARY = os.environ.get("COMPANION_PIPER_BINARY", "piper")
# ---------------------------------------------------------------------------
# Smoothness / resource caps — Pi Zero 2 W (512 MB RAM, 4x Cortex-A53)
# See README "Will it run smoothly?" for the measured budget.
# LITE_MODE is ON by default in v1: the robot starts voice-only, no
# camera face-follow, slower face animation — the smoothest + cheapest
# first build. Set COMPANION_LITE_MODE=0 to run the full-speed face.
# The camera is a separate, later add-on (see below).
# ---------------------------------------------------------------------------
LITE_MODE = os.environ.get("COMPANION_LITE_MODE", "1") in ("1", "true", "yes")
# Whisper tiny pulls in torch (~300+ MB RAM) — never the default here.
# It is only used if explicitly allowed; otherwise Vosk is forced.
WHISPER_ALLOWED = os.environ.get("COMPANION_ALLOW_WHISPER", "0") in ("1", "true", "yes")
# STT: max seconds recorded per utterance (streaming, stops early on silence).
STT_MAX_DURATION_S = float(os.environ.get("COMPANION_STT_MAX_DURATION_S", "8"))
# Seconds of silence that end an utterance (streaming Vosk, see speech.py).
STT_SILENCE_TIMEOUT_S = 2.0
# Push-to-talk button (BCM pin, active-low). Also used to skip wake-word.
BUTTON_PIN = 17

# ---------------------------------------------------------------------------
# Face (SSD1306 OLED, 128x64)
# ---------------------------------------------------------------------------
OLED_WIDTH = 128
OLED_HEIGHT = 64
OLED_I2C_ADDRESS = 0x3C
BLINK_INTERVAL_S = (2.5, 5.0)  # random blink every 2.5–5 s
FACE_FPS = 10
# Lite mode: slower face animation saves CPU (applied in main.py).
FACE_FPS_LITE = 6

# ---------------------------------------------------------------------------
# Head servos (SG90, hardware PWM)
# ---------------------------------------------------------------------------
PAN_SERVO_PIN = 12    # hardware PWM0
TILT_SERVO_PIN = 13   # hardware PWM1
PAN_LIMIT_DEG = 60    # keep inside +/-60 (SG90 dead bands at the ends)
TILT_LIMIT_DEG = 30
TILT_ENABLED = True   # set False for a pan-only build (fixed head tilt)
PAN_CENTER_DEG = 0
TILT_CENTER_DEG = -8  # slight downward tilt looks at a seated person

# ---------------------------------------------------------------------------
# Camera face-follow — OPTIONAL add-on in v1, not part of the first build.
# The v1 robot starts WITHOUT a camera (voice, OLED face, servos only).
# To add one later: plug in a Pi Camera Module 3 + Pi Zero CSI cable
# (30 cm) — or any UVC USB webcam — and run with
#   python3 pi/main.py --camera
# or set COMPANION_CAMERA_ENABLED=1. No rebuild needed: the code and the
# housing (camera hole in head_front) already support it.
# Preferred: Pi Camera Module 3 via Picamera2 (CSI ribbon).
# Fallback: any UVC USB webcam via OpenCV (appears as /dev/video0).
# The head follows the largest detected face at low resolution; the
# follow loop pauses while listening/speaking so STT/TTS get the CPU.
# ---------------------------------------------------------------------------
CAMERA_ENABLED = os.environ.get(
    "COMPANION_CAMERA_ENABLED", "0"
) in ("1", "true", "yes")
CAMERA_SOURCE = "auto"  # "auto" | "picamera" | "usb"
CAMERA_INDEX = 0        # USB webcam device index (/dev/video0)
FRAME_WIDTH = 320       # low res on purpose: the Zero 2 W tracks at ~5 fps
FRAME_HEIGHT = 240
FOLLOW_FPS = 5
FOLLOW_SMOOTHING = 0.35  # 0..1, higher = faster but twitchier
FOLLOW_DEAD_ZONE_PX = 12
# Frame-skipping: run Haar detection only every Nth frame and reuse the
# last face rect in between. Haar on 320x240 costs ~100-200 ms on the
# Zero 2 W, so detecting every frame caps the loop at ~5 fps anyway;
# detecting on a 160-wide downscale every 3rd frame is ~4x cheaper and
# the head still moves smoothly (servos are slow by comparison).
FOLLOW_DETECT_EVERY = int(os.environ.get("COMPANION_FOLLOW_DETECT_EVERY", "3"))
FOLLOW_DETECT_WIDTH = 160  # detection resolution (rect scaled back up)
# Lite mode follow fps (only used when the camera is enabled with
# --camera; the face still runs at the lite 6 fps in that case).
FOLLOW_FPS_LITE = 3
