"""Mode VOD : dernier stream archivé Twitch, AUDIO seulement des N premières heures, transcrit en .srt horodaté."""
import argparse, json, time
from pathlib import Path
from outils import charger_config, yt_dlp, run, sortie, outil, whisper

ap = argparse.ArgumentParser()
ap.add_argument("--chaine", required=True); ap.add_argument("--heures-max", type=float, default=2)
a = ap.parse_args()
dossier = Path(charger_config()["dossiers"]["sources"]); dossier.mkdir(parents=True, exist_ok=True)
ff = outil("ffmpeg")
r = run(yt_dlp() + ["--flat-playlist", "-J", "--playlist-end", "1", f"https://www.twitch.tv/{a.chaine}/videos?filter=archives&sort=time"])
try: vod = (json.loads(r.stdout).get("entries") or [None])[0]
except Exception: vod = None
if not vod: sortie({"ok": False, "erreur": f"aucune VOD pour {a.chaine}"}); raise SystemExit(1)
ts = vod.get("timestamp") or vod.get("release_timestamp")
age_max = charger_config().get("fraicheur", {}).get("vod_age_max_h", 30)
if ts and (time.time() - ts) / 3600 > age_max:
    sortie({"ok": False, "erreur": f"dernière VOD de {a.chaine} trop ancienne ({round((time.time()-ts)/3600)} h), pas du jour"}); raise SystemExit(1)
base = dossier / f"vod-{a.chaine}-{vod['id']}"
fin = int(min(a.heures_max * 3600, float(vod.get("duration") or a.heures_max * 3600)))
run(yt_dlp() + ["-q", "--no-warnings", "-f", "Audio_Only/bestaudio/worst", "--download-sections", f"*0-{fin}", "-o", f"{base}.%(ext)s", vod["url"]])
audio = next((p for p in dossier.glob(base.name + ".*") if p.suffix != ".srt"), None)
if not audio: sortie({"ok": False, "erreur": "téléchargement audio échoué"}); raise SystemExit(1)
wav = base.with_suffix(".wav")
run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(audio), "-vn", "-ar", "16000", "-ac", "1", str(wav)])
def t(s): ms = int(round(s * 1000)); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
srt = base.with_suffix(".srt")
with srt.open("w", encoding="utf-8") as f:
    for i, s in enumerate(whisper(wav), 1):
        f.write(f"{i}\n{t(s.start)} --> {t(s.end)}\n{s.text.strip()}\n\n")
audio.unlink(missing_ok=True); wav.unlink(missing_ok=True)
sortie({"ok": srt.exists(), "chaine": a.chaine, "vod_url": vod["url"], "vod_id": f"twitch-vod:{vod['id']}",
        "titre": vod.get("title"), "transcrit_jusqua_s": fin, "srt": str(srt)})
