"""Transforme une vidéo source en Short vertical 1080x1920 : fond flou + vidéo centrée, sous-titres blancs
par groupes de 1 à 3 mots (faster-whisper), mot important surligné, crédit du streamer, logo.
Usage : faire_clip.py --source x.mp4 --sortie y.mp4 [--debut 12.5 --fin 48] [--credit twitch.tv/emiru]
        [--mots-cles "satoshi,identity"] [--couleur "#3CFF5A"] [--sans-sous-titres] [--texte-fin "WOULD YOU?"]
--texte-fin : courte question affichée à l'écran sur les dernières secondes (au lieu d'une question dans la légende).
Le clip final doit durer au plus config.montage.duree_max_s : sinon le script refuse (redonne --debut/--fin plus serrés)."""
import argparse, json, re, shutil, tempfile, uuid
from pathlib import Path
from outils import outil, run, sortie, whisper, police_gras, FONTS, LOGO, PROJET

ap = argparse.ArgumentParser()
ap.add_argument("--source", required=True); ap.add_argument("--sortie", required=True)
ap.add_argument("--debut", type=float, default=-1); ap.add_argument("--fin", type=float, default=-1)
ap.add_argument("--credit", default=""); ap.add_argument("--langue", default="auto")
ap.add_argument("--mots-cles", default=""); ap.add_argument("--couleur", default="#3CFF5A")
ap.add_argument("--sans-sous-titres", action="store_true")
ap.add_argument("--texte-fin", default="")
a = ap.parse_args()
mont = json.loads((PROJET / "config.json").read_text(encoding="utf-8")).get("montage", {})
DUREE_MAX = float(mont.get("duree_max_s", 35)); FIN_S = float(mont.get("texte_fin_s", 2.5))
ff, ffprobe = outil("ffmpeg"), outil("ffprobe")
src, out = Path(a.source).resolve(), Path(a.sortie).resolve()
out.parent.mkdir(parents=True, exist_ok=True)
tr = Path(tempfile.gettempdir()) / f"clip-{uuid.uuid4().hex[:8]}"; tr.mkdir()

VIDES = set("THE AND THAT THIS WITH JUST LIKE YEAH WHAT WHEN THEY THEM THEIR THERE THESE GONNA WANNA REALLY ABOUT BECAUSE "
            "SHOULD WOULD COULD BEEN HAVE WERE YOUR YOU'RE Y'ALL OKAY RIGHT THINK KNOW GOING SOMETHING ACTUALLY LITERALLY "
            "PEOPLE EVERYBODY".split())

def ass_t(s):
    cs = round(s * 100); return f"{cs//360000}:{cs//6000%60:02}:{cs%6000/100:05.2f}"

try:
    base = tr / "base.mp4"
    cut = (["-ss", str(a.debut)] if a.debut >= 0 else []) + (["-to", str(a.fin)] if a.fin > 0 else [])
    r = run([ff, "-hide_banner", "-loglevel", "error", "-y", *cut, "-i", str(src), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(base)])
    if r.returncode: raise RuntimeError("découpe ffmpeg échouée : " + r.stderr[-300:])
    d_base = float(run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(base)]).stdout)
    if d_base > DUREE_MAX + 0.5:
        raise RuntimeError(f"clip de {d_base:.1f} s, au-delà de {DUREE_MAX:.0f} s (config.montage.duree_max_s) : "
                           "lance scripts/reperes.py et redonne --debut/--fin pour finir sur la réaction")

    a_st = False
    if not a.sans_sous_titres:
        wav = tr / "audio.wav"
        run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(base), "-vn", "-ar", "16000", "-ac", "1", str(wav)])
        mots = []
        for seg in whisper(wav, a.langue, mots=True):
            for w in seg.words or []:
                t = re.sub(r"\[[^\]]*\]|\([^)]*\)|[{}\\]", "", w.word).strip()
                t = re.sub(r"^[-–—>]+\s*", "", t).strip()
                if not t or re.fullmatch(r"[-–—.]+", t): continue
                mots.append({"t": t.upper(), "d": w.start, "f": w.end})
        groupes, g = [], []
        for i, m in enumerate(mots):
            g.append(m)
            fin = (i == len(mots) - 1 or len(g) >= 3 or len(" ".join(x["t"] for x in g)) >= 16
                   or re.search(r"[.?!,]$", m["t"]) or mots[i + 1]["d"] - m["f"] > 0.5)
            if fin: groupes.append(g); g = []
        cles = [c.strip().upper() for c in a.mots_cles.split(",") if c.strip()]
        h = a.couleur.lstrip("#"); bgr = h[4:6] + h[2:4] + h[0:2]
        ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0", "",
               "[V4+ Styles]",
               "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
               "Style: Default,Archivo Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,6,3,2,70,70,430,1",
               "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        for k, gr in enumerate(groupes):
            nus = [re.sub(r"[^\w']", "", x["t"]) for x in gr]
            cible = -1
            if cles:
                for j, n in enumerate(nus):
                    if any(n.startswith(c) for c in cles): cible = j
            else:
                best = 5
                for j, n in enumerate(nus):
                    if n not in VIDES and (len(n) > best or n.isdigit()): best, cible = len(n), j
            parts = [f"{{\\c&H{bgr}&\\fscx112\\fscy112}}{x['t']}{{\\c&HFFFFFF&\\fscx100\\fscy100}}" if j == cible else x["t"]
                     for j, x in enumerate(gr)]
            d, f = gr[0]["d"], gr[-1]["f"]
            if k + 1 < len(groupes) and groupes[k + 1][0]["d"] - f < 0.3: f = groupes[k + 1][0]["d"]
            if f <= d: f = d + 0.3
            ass.append(f"Dialogue: 0,{ass_t(d)},{ass_t(f)},Default,,0,0,0,,{{\\fad(40,0)\\t(0,80,\\fscx104\\fscy104)\\t(80,160,\\fscx100\\fscy100)}}{' '.join(parts)}")
        (tr / "subs.ass").write_text("\n".join(ass), encoding="utf-8")
        a_st = bool(groupes)

    shutil.copy(LOGO, tr / "logo.png")
    fl = ("[0:v]split=2[a][b];"
          "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:2,eq=brightness=-0.12[fond];"
          "[b]scale=1080:1920:force_original_aspect_ratio=decrease[av];[fond][av]overlay=(W-w)/2:(H-h)/2[v1];"
          "[1:v]scale=110:110[lg];[v1][lg]overlay=W-w-40:60[v2]")
    last = "v2"
    if a.credit:
        (tr / "credit.txt").write_text(a.credit, encoding="utf-8")
        fl += (f";[v2]drawtext=textfile=credit.txt:fontfile='{police_gras()}':fontsize=40:fontcolor=white:"
               "box=1:boxcolor=black@0.55:boxborderw=14:x=40:y=80[v3]"); last = "v3"
    if a.texte_fin:
        (tr / "fin.txt").write_text(a.texte_fin.upper(), encoding="utf-8")
        t0 = max(0.0, d_base - FIN_S)
        fl += (f";[{last}]drawtext=textfile=fin.txt:fontfile='{FONTS / 'ArchivoBlack-Regular.ttf'}':fontsize=78:fontcolor=white:"
               f"box=1:boxcolor=black@0.6:boxborderw=24:x=(w-tw)/2:y=300:enable='gte(t,{t0:.2f})'[vf]"); last = "vf"
    if a_st:
        fl += f";[{last}]subtitles=subs.ass:fontsdir='{FONTS}'[v4]"; last = "v4"
    fl += f";[{last}]format=yuv420p[out]"
    r = run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", "base.mp4", "-loop", "1", "-i", "logo.png",
             "-filter_complex", fl, "-map", "[out]", "-map", "0:a?", "-shortest", "-r", "30", "-c:v", "libx264",
             "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)], cwd=tr)
    if r.returncode: raise RuntimeError("composition ffmpeg échouée : " + r.stderr[-300:])
    duree = float(run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)]).stdout)
    sortie({"ok": True, "fichier": str(out), "duree": round(duree, 1), "sous_titres": a_st, "texte_fin": a.texte_fin or None,
            "taille_mo": round(out.stat().st_size / 2**20, 1)})
except Exception as e:
    sortie({"ok": False, "erreur": str(e)})
finally:
    shutil.rmtree(tr, ignore_errors=True)
