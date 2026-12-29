#!/usr/bin/env bash
# Installe les outils de la routine (idempotent). Lancer depuis la racine du dépôt : bash setup.sh
set -e
command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; }
pip install -q --upgrade yt-dlp faster-whisper "av<16" 2>/dev/null
# Voix de narration (scripts/narrer.py) : Kokoro, ~120 Mo. Un échec ici ne bloque pas la routine (clips sans voix).
pip install -q kokoro-onnx 2>/dev/null || echo "voix indisponible : kokoro-onnx"
V="${UTV_VOIX:-$HOME/.cache/unskippedtv}"; mkdir -p "$V"
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do
  [ -s "$V/$f" ] || { curl -fsSL -o "$V/$f.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f" \
    && mv "$V/$f.part" "$V/$f"; } || echo "voix indisponible : $f"
done
python3 -c "import faster_whisper, yt_dlp; print('outils ok')"
