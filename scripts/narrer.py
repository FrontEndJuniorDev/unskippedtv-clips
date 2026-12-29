"""Ajoute une voix de narration (Kokoro, voix de synthèse locale et gratuite) à un clip source, AVANT faire_clip.py.

Pourquoi : un clip brut d'un autre créateur est du contenu « réutilisé ». Un commentaire en voix off est ce que les
plateformes citent comme apport original (YouTube : clips avec narration ; Instagram : commentaire ou voix off).

Usage : narrer.py --source x.mp4 --debut 3 --fin 18 --sortie sources/x-voix.mp4 --lignes lignes.json [--voix am_michael]
lignes.json : [{"t": 0, "mode": "sur", "texte": "..."}, {"t": 9.4, "mode": "gel", "texte": "..."}]
  t    : seconde dans le clip DÉCOUPÉ (0 = --debut).
  mode : "sur" = la voix parle par-dessus, le son du clip est baissé ; à garder pour un passage sans parole importante.
         "gel" = l'image se fige pendant que la voix parle, puis le clip reprend (rien du clip n'est couvert).
Ensuite : faire_clip.py --source sources/x-voix.mp4 (sans --debut/--fin) ; Whisper sous-titre aussi la voix.
La sortie JSON donne la durée finale et la part du clip où la voix parle. Modèle téléchargé par setup.sh."""
import argparse, json, os, shutil, tempfile, wave
from pathlib import Path
from outils import outil, run, sortie

p = argparse.ArgumentParser()
p.add_argument("--source", required=True); p.add_argument("--sortie", required=True)
p.add_argument("--debut", type=float, default=0); p.add_argument("--fin", type=float, required=True)
p.add_argument("--lignes", required=True); p.add_argument("--voix", default="am_michael")
p.add_argument("--vitesse", type=float, default=1.12); p.add_argument("--baisse", type=float, default=0.18)
a = p.parse_args()
MOD = Path(os.environ.get("UTV_VOIX", Path.home() / ".cache/unskippedtv"))
ff, ffprobe = outil("ffmpeg"), outil("ffprobe")
tr = Path(tempfile.mkdtemp(prefix="voix-"))


def ffm(*args):
    r = run([ff, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)])
    if r.returncode: raise RuntimeError("ffmpeg : " + r.stderr[-400:])


try:
    import numpy as np
    from kokoro_onnx import Kokoro
    duree = a.fin - a.debut
    lignes = sorted(json.loads(Path(a.lignes).read_text(encoding="utf-8")), key=lambda x: x["t"])
    if not lignes: raise RuntimeError("aucune ligne de narration")
    k = Kokoro(str(MOD / "kokoro-v1.0.int8.onnx"), str(MOD / "voices-v1.0.bin"))
    for i, l in enumerate(lignes):
        if l["mode"] not in ("sur", "gel") or not 0 <= l["t"] < duree:
            raise RuntimeError(f"ligne {i} : mode « sur » ou « gel », et t entre 0 et {duree:.1f}")
        s, sr = k.create(l["texte"], voice=a.voix, speed=a.vitesse, lang="en-us")
        s = np.asarray(s, dtype=np.float32); s = s / max(1e-6, float(np.abs(s).max())) * 0.89
        l["wav"], l["d"] = tr / f"v{i}.wav", len(s) / sr + 0.12
        with wave.open(str(l["wav"]), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((s * 32767).astype("<i2").tobytes())
    ffm("-ss", a.debut, "-i", a.source, "-t", duree, "-vf", "fps=30,setsar=1", "-af", "aresample=48000,loudnorm=I=-16:TP=-1.5",
        "-ar", 48000, "-ac", 2, "-c:v", "libx264", "-preset", "veryfast", "-crf", 17, "-c:a", "pcm_s16le", tr / "b.mkv")
    # Découpe aux gels, chaque gel devient une image fixe avec silence, puis on recolle.
    fc, noms, t0, ajout, voix = [], [], 0.0, 0.0, []
    n = 0

    def morceau(d, f):
        global n
        if f - d < 0.04: return
        fc.append(f"[0:v]trim={d}:{f},setpts=PTS-STARTPTS[v{n}];[0:a]atrim={d}:{f},asetpts=PTS-STARTPTS[a{n}]")
        noms.append(f"[v{n}][a{n}]"); n += 1

    for l in lignes:
        if l["mode"] == "gel":
            morceau(t0, l["t"]); t0 = l["t"]
            fc.append(f"[0:v]trim=start={l['t']},setpts=PTS-STARTPTS,select='eq(n,0)',tpad=stop_mode=clone:stop_duration={l['d']},"
                      f"fps=30,trim=0:{l['d']},setpts=PTS-STARTPTS,eq=brightness=-0.08:saturation=0.6[v{n}];"
                      f"anullsrc=r=48000:cl=stereo,atrim=0:{l['d']}[a{n}]")
            noms.append(f"[v{n}][a{n}]"); n += 1
        l["ici"] = l["t"] + ajout
        if voix and l["ici"] < voix[-1][1]: raise RuntimeError(f"la ligne à {l['t']} s commence avant la fin de la précédente")
        voix.append((l["ici"], l["ici"] + l["d"]))
        if l["mode"] == "gel": ajout += l["d"]
    morceau(t0, duree)
    total = duree + ajout
    if voix[-1][1] > total + 0.05: raise RuntimeError("la dernière ligne dépasse la fin du clip : avance-la, raccourcis-la ou mets « gel »")
    fc.append("".join(noms) + f"concat=n={n}:v=1:a=1[v][ac]")
    sur = [f"between(t,{l['ici']:.2f},{l['ici'] + l['d']:.2f})" for l in lignes if l["mode"] == "sur"]
    fc.append("[ac]" + (f"volume='if({'+'.join(sur)},{a.baisse},1)':eval=frame" if sur else "anull") + "[c]")
    for i, l in enumerate(lignes):
        fc.append(f"[{i + 1}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={int(l['ici'] * 1000)}:all=1[n{i}]")
    fc.append("[c]" + "".join(f"[n{i}]" for i in range(len(lignes))) + f"amix=inputs={len(lignes) + 1}:normalize=0:duration=first,alimiter=limit=0.95:level=0[a]")
    entrees = [x for l in lignes for x in ("-i", l["wav"])]
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    ffm("-i", tr / "b.mkv", *entrees, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", 17, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", a.sortie)
    d = float(run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.sortie]).stdout)
    sortie({"ok": True, "fichier": a.sortie, "duree": round(d, 1), "part_voix": round(sum(f - x for x, f in voix) / d, 2),
            "lignes": [{"de": round(x, 2), "a": round(f, 2), "mode": l["mode"], "texte": l["texte"]} for (x, f), l in zip(voix, lignes)]})
except Exception as e:
    sortie({"ok": False, "erreur": str(e)}); raise SystemExit(1)
finally:
    shutil.rmtree(tr, ignore_errors=True)
