"""Télécharge un clip (URL Twitch/Kick) ou un passage de VOD (--debut/--fin en secondes)."""
import argparse
from pathlib import Path
from outils import charger_config, yt_dlp, run, sortie

ap = argparse.ArgumentParser()
ap.add_argument("--url", required=True); ap.add_argument("--nom", required=True)
ap.add_argument("--debut", type=float, default=-1); ap.add_argument("--fin", type=float, default=-1)
a = ap.parse_args()
dossier = Path(charger_config()["dossiers"]["sources"]); dossier.mkdir(parents=True, exist_ok=True)
extra = ["--download-sections", f"*{a.debut}-{a.fin}", "--force-keyframes-at-cuts"] if a.debut >= 0 and a.fin > a.debut else []
r = run(yt_dlp() + ["-q", "--no-warnings", "-f", "best[height<=1080][ext=mp4]/best[height<=1080]/best",
                    "--merge-output-format", "mp4", *extra, "-o", str(dossier / f"{a.nom}.%(ext)s"), a.url])
f = next((p for p in dossier.glob(f"{a.nom}.*") if p.suffix in (".mp4", ".mkv", ".webm", ".mov")), None)
sortie({"ok": bool(f), "fichier": str(f) if f else None, "taille_mo": round(f.stat().st_size / 2**20, 1) if f else 0,
        "erreur": None if f else (r.stderr.strip()[-500:] or "échec")})
