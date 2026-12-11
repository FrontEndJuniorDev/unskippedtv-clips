"""Vérifie un clip pour TikTok / Shorts / Reels et le convertit en 9:16 (1080x1920, h264) si besoin."""
import argparse, json
from pathlib import Path
from outils import outil, run, sortie

ap = argparse.ArgumentParser(); ap.add_argument("--chemin", required=True); ap.add_argument("--pas-de-conversion", action="store_true")
a = ap.parse_args(); ff, fp = outil("ffmpeg"), outil("ffprobe")
f = Path(a.chemin).resolve()
if not f.exists(): sortie({"ok": False, "problemes": [f"Fichier introuvable : {f}"]}); raise SystemExit
info = json.loads(run([fp, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(f)]).stdout)
v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
if not v: sortie({"ok": False, "problemes": ["Aucune piste vidéo"]}); raise SystemExit
l, h = int(v["width"]), int(v["height"])
rot = abs(int(next((x.get("rotation") for x in v.get("side_data_list", []) if "rotation" in x), 0) or v.get("tags", {}).get("rotate", 0)))
if rot in (90, 270): l, h = h, l
duree, taille = round(float(info["format"]["duration"]), 1), f.stat().st_size
pb, av = [], []
if duree < 3: pb.append(f"Trop court ({duree} s, minimum 3 s)")
if duree > 180: av.append("Plus de 180 s : YouTube ne le classera pas en Short")
if duree > 600: pb.append("Plus de 10 min : trop long pour TikTok via l'API")
if taille > 4000 * 2**20: pb.append("Fichier de plus de 4 Go")
if not au: av.append("Pas de piste audio")
ratio = h / l; vertical = abs(ratio - 16 / 9) < 0.02; codec_ok = v["codec_name"] == "h264" and f.suffix == ".mp4"
final, conv = f, False
if (not vertical or not codec_ok) and not a.pas_de_conversion and not pb:
    s = f.with_name(f.stem + "_9x16.mp4")
    flt = ("[0:v]split=2[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[fond];"
           "[b]scale=1080:1920:force_original_aspect_ratio=decrease[av];[fond][av]overlay=(W-w)/2:(H-h)/2,setsar=1[v]") if ratio < 16 / 9 else \
          "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v]"
    r = run([ff, "-y", "-v", "error", "-i", str(f), "-filter_complex", flt, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264",
             "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
             "-movflags", "+faststart", str(s)])
    if r.returncode or not s.exists(): pb.append("La conversion FFmpeg a échoué")
    else: final, conv, l, h, taille = s, True, 1080, 1920, s.stat().st_size
sortie({"ok": not pb, "fichier_final": str(final), "converti_9x16": conv, "duree": duree, "largeur": l, "hauteur": h,
        "taille": taille, "problemes": pb, "avertissements": av})
