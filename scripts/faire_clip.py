"""Transforme une vidéo source en Short vertical 1080x1920 : fond flou + vidéo centrée, sous-titres blancs
par groupes de 1 à 3 mots (faster-whisper), mot important surligné, crédit du streamer, logo.
Usage : faire_clip.py --source x.mp4 --sortie y.mp4 [--debut 12.5 --fin 48] [--credit twitch.tv/emiru]
        [--mots-cles "satoshi,identity"] [--couleur "#3CFF5A"] [--sans-sous-titres] [--texte-fin "WOULD YOU?"]
        [--accroche "HE DIDN'T SEE IT COMING"] [--teaser 23.4] [--zoom 1.3]
--zoom     : agrandit la vidéo au centre (1.0 = toute l'image, 1.3 = 30 % plus grande, côtés coupés). Une image 16:9 ne
             remplit qu'un tiers de l'écran vertical : zoomer quand l'action ou le visage est au centre de l'image.
--accroche : texte d'accroche (≤ 7 mots, anglais) affiché en haut dès la 1re image, pendant config.montage.accroche_s
             secondes (0 = tout le clip). C'est lui qui retient le spectateur sans le son pendant les 2 premières secondes.
--teaser   : instant (en secondes dans la SOURCE) du pic de réaction. Le clip commence par ces config.montage.teaser_s
             secondes de réaction (« cold open »), puis repart au début de l'histoire : le spectateur voit tout de suite
             qu'il va se passer quelque chose. La réaction revient à la fin, ce qui aide aussi la boucle.
--marge-accroche / --marge-sous-titres : distance (px, sur 1920) du texte d'accroche au haut et des sous-titres au bas,
             pour ne pas couvrir l'action (ex. montage haut en deux étages : --marge-accroche 200).
--corrections : mots mal entendus par Whisper, « entendu=correct » séparés par des virgules (ex. "jinxie=Jynxzi,lacey=Lacy") ;
             « mot= » supprime le mot. Une suite de mots marche si les deux côtés en ont autant ("a terrible=are terrible").
--texte-fin : courte question affichée à l'écran sur les dernières secondes (au lieu d'une question dans la légende).
La sortie JSON contient « accroche » : premier mot entendu, silence au début, texte, teaser (contrôle de l'étape 11c).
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
ap.add_argument("--zoom", type=float, default=-1)
ap.add_argument("--marge-accroche", type=int, default=360); ap.add_argument("--marge-sous-titres", type=int, default=430)
ap.add_argument("--corrections", default="")
ap.add_argument("--accroche", default=""); ap.add_argument("--teaser", type=float, default=-1)
a = ap.parse_args()
mont = json.loads((PROJET / "config.json").read_text(encoding="utf-8")).get("montage", {})
DUREE_MAX = float(mont.get("duree_max_s", 35)); FIN_S = float(mont.get("texte_fin_s", 2.5))
ZOOM = min(2.0, max(1.0, a.zoom if a.zoom > 0 else float(mont.get("zoom", 1.0))))
ACC_S = float(mont.get("accroche_s", 0)); TEASER_S = float(mont.get("teaser_s", 1.5))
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
    if a.teaser >= 0:
        # cold open : la réaction (teaser_s secondes autour du pic) d'abord, puis l'histoire depuis --debut
        t0 = max(0.0, a.teaser - TEASER_S / 3); t1 = t0 + TEASER_S
        d0 = max(0.0, a.debut); fin_tr = f":end={a.fin}" if a.fin > 0 else ""
        fc = (f"[0:v]trim=start={t0}:end={t1},setpts=PTS-STARTPTS[tv];[0:a]atrim=start={t0}:end={t1},asetpts=PTS-STARTPTS[ta];"
              f"[0:v]trim=start={d0}{fin_tr},setpts=PTS-STARTPTS[mv];[0:a]atrim=start={d0}{fin_tr},asetpts=PTS-STARTPTS[ma];"
              "[tv][ta][mv][ma]concat=n=2:v=1:a=1[v][a]")
        r = run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-filter_complex", fc, "-map", "[v]",
                 "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(base)])
    else:
        cut = (["-ss", str(a.debut)] if a.debut >= 0 else []) + (["-to", str(a.fin)] if a.fin > 0 else [])
        r = run([ff, "-hide_banner", "-loglevel", "error", "-y", *cut, "-i", str(src), "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(base)])
    if r.returncode: raise RuntimeError("découpe ffmpeg échouée : " + r.stderr[-300:])
    d_base = float(run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(base)]).stdout)
    if d_base > DUREE_MAX + 0.5:
        raise RuntimeError(f"clip de {d_base:.1f} s, au-delà de {DUREE_MAX:.0f} s (config.montage.duree_max_s) : "
                           "lance scripts/reperes.py et redonne --debut/--fin pour finir sur la réaction")

    a_st = False; premier_mot = None
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Default,Archivo Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,6,3,2,70,70,%d,1" % a.marge_sous_titres,
           # accroche : texte noir sur bandeau blanc opaque, en haut au-dessus de la vidéo (zone floue), lisible sans le son
           "Style: Accroche,Archivo Black,74,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,3,18,0,8,90,90,%d,1" % a.marge_accroche,
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    if a.accroche:
        txt = re.sub(r"[{}\\]", "", a.accroche.upper()).strip()
        fin_acc = d_base if ACC_S <= 0 else min(d_base, ACC_S)
        if a.texte_fin: fin_acc = min(fin_acc, max(0.5, d_base - FIN_S))  # laisse la place à la question de fin
        ass.append(f"Dialogue: 1,{ass_t(0)},{ass_t(fin_acc)},Accroche,,0,0,0,,{txt}")
    if not a.sans_sous_titres:
        wav = tr / "audio.wav"
        run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(base), "-vn", "-ar", "16000", "-ac", "1", str(wav)])
        mots = []
        corr = dict((x.strip() for x in c.split("=", 1)) for c in a.corrections.split(",") if "=" in c)
        corr = {k.lower(): v for k, v in corr.items()}
        for seg in whisper(wav, a.langue, mots=True):
            for w in seg.words or []:
                t = re.sub(r"\[[^\]]*\]|\([^)]*\)|[{}\\]", "", w.word).strip()
                t = re.sub(r"^[-–—>]+\s*", "", t).strip()
                nu = re.sub(r"[^\w'-]", "", t)
                if corr.get(nu.lower()) is not None: t = t.replace(nu, corr[nu.lower()]).strip()
                if not re.search(r"\w", t): continue
                t = re.sub(r"(?i)\b(\w*?)(fuck|shit|bitch|cunt)(\w*)", lambda m: m[1] + m[2][0] + "*" * (len(m[2]) - 1) + m[3], t)
                mots.append({"t": t.upper(), "d": w.start, "f": w.end})
        for avant, apres in corr.items():
            av, ap2 = avant.split(), apres.split()
            if len(av) < 2 or len(av) != len(ap2): continue
            nus = [re.sub(r"[^\w'-]", "", m["t"]).lower() for m in mots]
            for i in range(len(mots) - len(av) + 1):
                if nus[i:i + len(av)] == av:
                    for j, v in enumerate(ap2): mots[i + j]["t"] = mots[i + j]["t"].replace(re.sub(r"[^\w'-]", "", mots[i + j]["t"]), v.upper())
        groupes, g = [], []
        for i, m in enumerate(mots):
            g.append(m)
            fin = (i == len(mots) - 1 or len(g) >= 3 or len(" ".join(x["t"] for x in g)) >= 16
                   or re.search(r"[.?!,]$", m["t"]) or mots[i + 1]["d"] - m["f"] > 0.5)
            if fin: groupes.append(g); g = []
        if mots: premier_mot = round(mots[0]["d"], 2)
        cles = [c.strip().upper() for c in a.mots_cles.split(",") if c.strip()]
        h = a.couleur.lstrip("#"); bgr = h[4:6] + h[2:4] + h[0:2]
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
        a_st = bool(groupes)
    a_ass = a_st or bool(a.accroche)
    if a_ass: (tr / "subs.ass").write_text("\n".join(ass), encoding="utf-8")

    shutil.copy(LOGO, tr / "logo.png")
    fl = ("[0:v]split=2[a][b];"
          "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:2,eq=brightness=-0.12[fond];"
          f"[b]scale={round(1080 * ZOOM / 2) * 2}:1920:force_original_aspect_ratio=decrease,crop='min(iw,1080)':ih[av];"
          "[fond][av]overlay=(W-w)/2:(H-h)/2[v1];"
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
    if a_ass:
        fl += f";[{last}]subtitles=subs.ass:fontsdir='{FONTS}'[v4]"; last = "v4"
    fl += f";[{last}]format=yuv420p[out]"
    r = run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", "base.mp4", "-loop", "1", "-i", "logo.png",
             "-filter_complex", fl, "-map", "[out]", "-map", "0:a?", "-shortest", "-r", "30", "-c:v", "libx264",
             "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)], cwd=tr)
    if r.returncode: raise RuntimeError("composition ffmpeg échouée : " + r.stderr[-300:])
    duree = float(run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)]).stdout)
    acc = {"texte": a.accroche or None, "teaser": a.teaser >= 0, "premier_mot_s": premier_mot,
           "alerte": None}
    if not a.accroche and premier_mot is None:
        acc["alerte"] = "ni texte d'accroche ni parole : rien ne retient le spectateur dans les 2 premières secondes"
    elif premier_mot is not None and premier_mot > 1.0 and not a.teaser >= 0:
        acc["alerte"] = f"première parole à {premier_mot} s : commence plus tard (--debut) ou ajoute --teaser"
    sortie({"ok": True, "fichier": str(out), "duree": round(duree, 1), "sous_titres": a_st, "accroche": acc,
            "texte_fin": a.texte_fin or None,
            "taille_mo": round(out.stat().st_size / 2**20, 1)})
except Exception as e:
    sortie({"ok": False, "erreur": str(e)})
finally:
    shutil.rmtree(tr, ignore_errors=True)
