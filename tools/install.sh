#!/usr/bin/env bash
# Install the desktop companion robot on a Raspberry Pi Zero 2 W.
# Run on the Pi (not on a laptop):  bash tools/install.sh
# Safe to re-run; it skips steps that are already done.
set -euo pipefail

echo "== Desktop companion robot: install =="

sudo apt-get update
sudo apt-get install -y \
  python3-pip python3-venv python3-opencv \
  espeak-ng alsa-utils \
  i2c-tools libcamera-apps \
  portaudio19-dev

# Python environment (system packages for OpenCV: it is big and slow to
# build on a Zero 2 W, so we install it from apt and let venv see it).
python3 -m venv --system-site-packages ~/companion-venv
# shellcheck disable=SC1091
source ~/companion-venv/bin/activate
pip install --upgrade pip
pip install -r "$(dirname "$0")/../requirements.txt"

# Enable I2C (OLED), I2S (speaker amp) and camera in boot config.
# (raspi-config does the same; this is the non-interactive equivalent.)
sudo raspi-config nonint do_i2c 0 || true
grep -q "^dtparam=i2s=on" /boot/firmware/config.txt 2>/dev/null \
  || echo "dtparam=i2s=on" | sudo tee -a /boot/firmware/config.txt >/dev/null
grep -q "^camera_auto_detect=1" /boot/firmware/config.txt 2>/dev/null \
  || echo "camera_auto_detect=1" | sudo tee -a /boot/firmware/config.txt >/dev/null

# Vosk small English (India) model — offline STT.
if [ ! -d "$HOME/vosk-model-small-en-in-0.4" ]; then
  echo "Downloading Vosk model (~40 MB)..."
  cd "$HOME"
  wget -q https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip
  unzip -q vosk-model-small-en-in-0.4.zip
  rm vosk-model-small-en-in-0.4.zip
fi

# Piper voice (English, medium quality) — offline TTS.
if [ ! -f "$HOME/piper/en_US-lessac-medium.onnx" ]; then
  echo "Downloading Piper voice (~60 MB)..."
  mkdir -p "$HOME/piper"
  cd "$HOME/piper"
  wget -q https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx
  wget -q https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json
fi

# Piper binary (prebuilt arm64/aarch64 release; falls back to espeak if
# this step fails — TTS still works, just more robotic).
if ! command -v piper >/dev/null 2>&1; then
  echo "NOTE: 'piper' binary not installed. Install a prebuilt release from"
  echo "https://github.com/rhasspy/piper/releases into /usr/local/bin,"
  echo "or rely on the espeak fallback (set COMPANION_TTS_ENGINE=espeak)."
fi

echo ""
echo "== Done. Next steps: =="
echo "1. Set your LLM key:  export COMPANION_LLM_API_KEY='sk-...'"
echo "   (see README 'API key setup' — never commit a key)"
echo "2. Bench-test:  python3 pi/face.py  (OLED)  and  python3 pi/servos.py --test"
echo "3. Camera check: python3 pi/camera_follow.py --test"
echo "4. Run it:       python3 pi/main.py"
echo "A reboot is recommended so the I2C/I2S/camera settings take effect."
