#!/usr/bin/env bash
# Installe les outils de la routine (idempotent). Lancer depuis la racine du dépôt : bash setup.sh
set -e
command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; }
pip install -q --upgrade yt-dlp faster-whisper "av<16" 2>/dev/null
python3 -c "import faster_whisper, yt_dlp; print('outils ok')"
