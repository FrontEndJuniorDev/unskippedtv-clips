"""Créneaux de publication d'un jour : lesquels sont déjà pris, lesquels restent à remplir.

But : chaque jour a exactement `max_par_jour` clips (un par heure de `heures_publication`).
Sources des créneaux pris :
  - journal/publications.csv (lancer d'abord scripts/journaux.py pour avoir toutes les branches) ;
  - --occupes : heures `scheduledFor` (ISO, UTC ou avec fuseau) des posts TikTok vus dans
    vidiq_social_post_list (statuts scheduled, completed, inProgress, submitted), séparées par des virgules.
Usage : python3 scripts/creneaux.py [--jour AAAA-MM-JJ] [--occupes "2026-12-14T17:00:00Z,..."]
Sortie : pris, libres (avec `passe` si l'heure est déjà dépassée), a_preparer, budget_youtube.
"""
import argparse, csv, re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from outils import charger_config, sortie

cfg = charger_config()
pub = cfg["publication"]
tz = ZoneInfo(pub["fuseau"])
maintenant = datetime.now(tz)

ap = argparse.ArgumentParser()
ap.add_argument("--jour", default=maintenant.date().isoformat())
ap.add_argument("--occupes", default="")
a = ap.parse_args()
heures = pub["heures_publication"]
max_jour = pub.get("max_par_jour", len(heures))

def creneau(dt):
    """Heure de publication la plus proche (à 90 min près) parmi heures_publication, sinon HH:MM brut."""
    for h in heures:
        hh, mm = map(int, h.split(":"))
        cible = dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if abs((dt - cible).total_seconds()) <= 90 * 60:
            return h
    return dt.strftime("%H:%M")

pris = {}  # (jour, heure) -> source
j = Path(cfg["dossiers"]["publications"])
lignes_jour = 0
if j.exists():
    for r in csv.DictReader(j.read_text(encoding="utf-8").splitlines(), delimiter=";"):
        if (r.get("statut") or "").strip() in ("erreur", "rejete", "annule"):
            continue
        if r.get("date") == maintenant.date().isoformat():
            lignes_jour += 1
        txt = " ".join(r.get(k) or "" for k in ("tiktok", "youtube", "instagram"))
        m = re.search(r"(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2})", txt)
        if not m:
            continue
        dt = datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}").replace(tzinfo=tz)
        pris.setdefault((m.group(1), creneau(dt)), f"journal : {r.get('streamer')} ({r.get('fichier')})")

for s in filter(None, (x.strip() for x in a.occupes.split(","))):
    dt = datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(tz)
    pris.setdefault((dt.date().isoformat(), creneau(dt)), "vidIQ (scheduledFor)")

occ = sorted((h, src) for (d, h), src in pris.items() if d == a.jour)
libres = []
for h in heures:
    if (a.jour, h) in pris:
        continue
    hh, mm = map(int, h.split(":"))
    dt = datetime.fromisoformat(a.jour).replace(hour=hh, minute=mm, tzinfo=tz)
    libres.append({"heure": h, "publish_at": dt.isoformat(), "passe": dt <= maintenant + timedelta(minutes=10)})
a_preparer = max(0, min(len(libres), max_jour - len(occ)))
sortie({
    "jour": a.jour,
    "maintenant": maintenant.isoformat(timespec="minutes"),
    "pris": [{"heure": h, "source": s} for h, s in occ],
    "libres": libres[:a_preparer],
    "a_preparer": a_preparer,
    "budget_youtube": max(0, 3 - lignes_jour),
    "note": "budget_youtube = envois YouTube restants aujourd'hui (offre gratuite vidIQ : 3/jour, d'après les publications du jour dans le journal).",
})
