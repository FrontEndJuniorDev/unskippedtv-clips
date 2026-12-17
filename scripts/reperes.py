"""Repères pour choisir où couper un clip : transcription horodatée + pics de volume (cris, rires = réactions).
Usage : reperes.py --source x.mp4 [--langue auto] [--pics 6]
Sortie JSON : duree, phrases [{d, f, texte}], pics [{t, db}] (du plus fort au moins fort, espacés d'au moins 2 s),
fin_conseillee (fin du pic le plus fort de la 2e moitié du clip + marge, pour finir pile sur la réaction),
debut_conseille (0,3 s avant la première phrase), teaser_conseille (pic le plus fort, pour faire_clip --teaser)."""
import argparse, array, json, math, re, shutil, tempfile, uuid
from pathlib import Path
from outils import outil, run, sortie, whisper, PROJET

ap = argparse.ArgumentParser()
ap.add_argument("--source", required=True); ap.add_argument("--langue", default="auto")
ap.add_argument("--pics", type=int, default=6)
a = ap.parse_args()
cfg = json.loads((PROJET / "config.json").read_text(encoding="utf-8")).get("montage", {})
marge = float(cfg.get("marge_apres_reaction_s", 0.6))
ff = outil("ffmpeg")
src = Path(a.source).resolve()
tr = Path(tempfile.gettempdir()) / f"rep-{uuid.uuid4().hex[:8]}"; tr.mkdir()
PAS = 0.25  # secondes par mesure de volume
try:
    wav = tr / "audio.wav"
    r = run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vn", "-ar", "16000", "-ac", "1", str(wav)])
    if r.returncode: raise RuntimeError("extraction audio échouée : " + r.stderr[-300:])
    brut = array.array("h"); brut.frombytes(wav.read_bytes()[44:])
    n = int(16000 * PAS); dbs = []
    for i in range(0, len(brut) - n + 1, n):
        bloc = brut[i:i + n]
        rms = math.sqrt(sum(x * x for x in bloc) / n) or 1
        dbs.append(round(20 * math.log10(rms / 32768), 1))
    duree = round(len(brut) / 16000, 1)
    ordre = sorted(range(len(dbs)), key=lambda i: dbs[i], reverse=True)
    pics = []
    for i in ordre:
        t = i * PAS
        if all(abs(t - p["t"]) >= 2 for p in pics): pics.append({"t": round(t, 2), "db": dbs[i]})
        if len(pics) >= a.pics: break
    # fin de la réaction : après le pic le plus fort de la 2e moitié, on avance tant que le volume reste à moins de 12 dB du pic
    fin = None
    moitie = [p for p in pics if p["t"] >= duree / 2]
    if moitie:
        i = int(moitie[0]["t"] / PAS)
        while i + 1 < len(dbs) and dbs[i + 1] > moitie[0]["db"] - 12 and (i + 1) * PAS - moitie[0]["t"] < 4: i += 1
        fin = round(min(duree, (i + 1) * PAS + marge), 1)
    phrases = []
    for s in whisper(wav, a.langue):
        t = re.sub(r"\s+", " ", s.text).strip()
        if t: phrases.append({"d": round(s.start, 1), "f": round(s.end, 1), "texte": t})
    # début : 0,3 s avant la première phrase (pas de silence ni d'intro : le spectateur décide en 1 à 2 s)
    debut = round(max(0.0, phrases[0]["d"] - 0.3), 1) if phrases else 0.0
    teaser = pics[0]["t"] if pics and pics[0]["t"] > debut + 3 else None
    sortie({"ok": True, "duree": duree, "phrases": phrases, "pics": pics, "fin_conseillee": fin,
            "debut_conseille": debut, "teaser_conseille": teaser,
            "note": "Une fin conseillée n'est qu'une piste : vérifie dans les phrases que la chute est entendue avant de couper."})
except Exception as e:
    sortie({"ok": False, "erreur": str(e)})
finally:
    shutil.rmtree(tr, ignore_errors=True)
