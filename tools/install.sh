#!/usr/bin/env bash
# Install the desktop companion robot on a Raspberry Pi Zero 2 W.
# Run on the Pi (not on a laptop):  bash tools/install.sh
# Safe to re-run; it skips steps that are already done.
# Order matters: system libraries FIRST (OpenCV / audio need them),
# then the Python venv, then models. Each step checks itself and
# prints a clear error instead of failing silently later.
set -euo pipefail

echo "== Desktop companion robot: install =="

# --- 0. Fail fast: right machine, enough disk / RAM -------------------------
if ! grep -qi "raspberry pi" /proc/device-tree/model 2>/dev/null; then
  echo "WARNING: this does not look like a Raspberry Pi — continuing anyway"
  echo "         (install.sh is meant for the Pi; on a laptop use pip + tests)."
fi
FREE_GB=$(df --output=avail -BG "$HOME" | tail -1 | tr -dc '0-9')
if [ "${FREE_GB:-0}" -lt 2 ]; then
  echo "ERROR: need at least 2 GB free disk (have ${FREE_GB} GB). Free space and re-run."
  exit 1
fi
echo "Disk free: ${FREE_GB} GB — OK"

# --- 1. System libraries (before pip: cv2 / sounddevice need these) --------
echo "Installing system packages (apt)..."
sudo apt-get update
sudo apt-get install -y \
  python3-pip python3-venv python3-opencv python3-picamera2 \
  espeak-ng alsa-utils \
  i2c-tools libcamera-apps \
  portaudio19-dev libasound2-dev \
  libgl1 libglib2.0-0 libatlas-base-dev
# ^ libgl1 / libglib2.0-0: OpenCV needs them or `import cv2` fails with
#   "libGL.so.1: cannot open shared object file" — the most common
#   first-install error on Pi OS Lite.
for cmd in python3 pip3 arecord aplay i2cdetect libcamera-hello; do
  command -v "$cmd" >/dev/null 2>&1 || echo "WARNING: '$cmd' not found after apt install"
done

# --- 2. Python environment --------------------------------------------------
# System packages for OpenCV: it is big and slow to build on a Zero 2 W,
# so we install it from apt and let venv see it.
python3 -m venv --system-site-packages ~/companion-venv
# shellcheck disable=SC1091
source ~/companion-venv/bin/activate
pip install --upgrade pip
pip install -r "$(dirname "$0")/../requirements.txt"

# --- 3. Enable I2C (OLED), I2S (speaker amp) and camera ---------------------
# (raspi-config does the same; this is the non-interactive equivalent.)
sudo raspi-config nonint do_i2c 0 || true
CONFIG_TXT=""
for p in /boot/firmware/config.txt /boot/config.txt; do
  [ -f "$p" ] && CONFIG_TXT="$p" && break
done
if [ -n "$CONFIG_TXT" ]; then
  grep -q "^dtparam=i2s=on" "$CONFIG_TXT" 2>/dev/null \
    || echo "dtparam=i2s=on" | sudo tee -a "$CONFIG_TXT" >/dev/null
  # MAX98357A is a plain I2S DAC: the hifiberry-dac overlay exposes it
  # as an ALSA card. Without it, `aplay -l` shows no I2S device and
  # the speaker stays silent (a common "compilation" / setup error).
  grep -q "^dtoverlay=hifiberry-dac" "$CONFIG_TXT" 2>/dev/null \
    || echo "dtoverlay=hifiberry-dac" | sudo tee -a "$CONFIG_TXT" >/dev/null
  grep -q "^camera_auto_detect=1" "$CONFIG_TXT" 2>/dev/null \
    || echo "camera_auto_detect=1" | sudo tee -a "$CONFIG_TXT" >/dev/null
  grep -q "^dtparam=i2c_arm=on" "$CONFIG_TXT" 2>/dev/null \
    || echo "dtparam=i2c_arm=on" | sudo tee -a "$CONFIG_TXT" >/dev/null
else
  echo "WARNING: no config.txt found — enable I2C/I2S/camera with raspi-config."
fi

# --- 4. Vosk small English (India) model — offline STT ----------------------
if [ ! -d "$HOME/vosk-model-small-en-in-0.4" ]; then
  echo "Downloading Vosk model (~40 MB)..."
  cd "$HOME"
  wget -q --tries=3 https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip \
    || { echo "ERROR: Vosk download failed — check internet and re-run."; exit 1; }
  unzip -q vosk-model-small-en-in-0.4.zip
  rm vosk-model-small-en-in-0.4.zip
fi

# --- 5. Piper voice (English, medium quality) — offline TTS -----------------
if [ ! -f "$HOME/piper/en_US-lessac-medium.onnx" ]; then
  echo "Downloading Piper voice (~60 MB)..."
  mkdir -p "$HOME/piper"
  cd "$HOME/piper"
  wget -q --tries=3 https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx \
    || { echo "ERROR: Piper voice download failed — check internet and re-run."; exit 1; }
  wget -q --tries=3 https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json \
    || echo "WARNING: Piper voice config (.json) download failed — TTS may still work."
fi

# Piper binary (prebuilt arm64/aarch64 release; falls back to espeak if
# this step fails — TTS still works, just more robotic).
if ! command -v piper >/dev/null 2>&1; then
  echo "NOTE: 'piper' binary not installed. Install a prebuilt release from"
  echo "https://github.com/rhasspy/piper/releases into /usr/local/bin,"
  echo "or rely on the espeak fallback (set COMPANION_TTS_ENGINE=espeak)."
fi

# --- 6. First-boot checklist -------------------------------------------------
echo ""
echo "== First-boot checklist (do these, in order) =="
echo "1. REBOOT so the I2C/I2S/camera settings take effect."
echo "2. Set your LLM key:  export COMPANION_LLM_API_KEY='sk-...'"
echo "   (see README 'API key setup' — never commit a key)"
echo "3. Run the preflight:  python3 pi/main.py --preflight"
echo "   (or: python3 pi/preflight.py) — it lists what works / is degraded."
echo "4. Run the module checks:  python3 checks/check_all.py"
echo "   Fix any FAIL first — one module at a time, power first."
echo "5. Bench-test:  python3 pi/face.py  (OLED)  and  python3 pi/servos.py --test"
echo "6. Camera check: python3 pi/camera_follow.py --test"
echo "7. Run it:       python3 pi/main.py"
echo "   Smoothest first run:  python3 pi/main.py --lite   (voice-only)"
echo ""
echo "If it lags: use --lite, or set COMPANION_FOLLOW_DETECT_EVERY=5."
echo "See README 'Will it run smoothly?' for the full budget."
