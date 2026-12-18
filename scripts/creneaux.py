"""Créneaux de publication : lesquels sont vraiment pris, lesquels restent à remplir, et le quota YouTube.

But : chaque jour a exactement `max_par_jour` clips (un par heure de `heures_publication`).

Source de vérité = l'état réel de vidIQ (des posts peuvent être faits en dehors de la routine,
par exemple par l'ancienne tâche du PC) :
  --vidiq FICHIER : la réponse JSON brute de vidiq_social_post_list (toutes plateformes, fenêtre
      d'aujourd'hui 00:00 à +3 jours, heure de Toronto), enregistrée telle quelle dans un fichier.
      Plusieurs pages : passer plusieurs fichiers séparés par des virgules.
      - TIKTOK / INSTAGRAM non annulés et non échoués avec un scheduledFor -> créneau pris.
      - YOUTUBE non annulés et non échoués envoyés (startedAt/completedAt) aujourd'hui, heure du
        Pacifique (remise à zéro de vidIQ) -> envois YouTube déjà utilisés.
  Sans --vidiq, repli sur journal/publications.csv (moins fiable : il ignore les posts faits hors routine)
  et --occupes "<scheduledFor,...>" (ancienne option, gardée).

Usage : python3 scripts/creneaux.py [--heures 14:00,17:00,20:00] [--jour AAAA-MM-JJ] [--vidiq /tmp/vidiq-posts.json] [--jours-suivants 2]
Sortie : pris, libres (avec `passe`), a_preparer, budget_youtube, prochains_libres (jours suivants),
         source, avertissements.
"""
import argparse, csv, json, re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from outils import charger_config, sortie

cfg = charger_config()
pub = cfg["publication"]
tz = ZoneInfo(pub["fuseau"])
tz_quota = ZoneInfo("America/Los_Angeles")  # quota YouTube vidIQ : remise à zéro à minuit, heure du Pacifique
QUOTA_YT = pub.get("quota_youtube_jour", 3)
maintenant = datetime.now(tz)

ap = argparse.ArgumentParser()
ap.add_argument("--jour", default=maintenant.date().isoformat())
ap.add_argument("--vidiq", default="", help="fichier(s) JSON bruts de vidiq_social_post_list, séparés par des virgules")
ap.add_argument("--occupes", default="", help="(repli) scheduledFor séparés par des virgules")
ap.add_argument("--jours-suivants", type=int, default=2)
ap.add_argument("--heures", default="", help="heures du jour HH:MM séparées par des virgules (tableau Notion « 🕐 Heures de publication ») ; remplace publication.heures_publication")
ap.add_argument("--maintenant", default="", help="(tests) heure actuelle ISO")
a = ap.parse_args()
if a.maintenant:
    maintenant = datetime.fromisoformat(a.maintenant.replace("Z", "+00:00")).astimezone(tz)
heures = [h.strip() for h in a.heures.split(",") if h.strip()] or pub["heures_publication"]
if any(not re.fullmatch(r"\d{2}:\d{2}", h) for h in heures):
    raise SystemExit(f"--heures invalide : {heures}")
heures = sorted(heures)
max_jour = pub.get("max_par_jour", len(heures))
INACTIFS = {"cancelled", "failed"}


def creneau(dt):
    """Heure de publication la plus proche (à 90 min près) parmi heures_publication, sinon HH:MM brut."""
    for h in heures:
        hh, mm = map(int, h.split(":"))
        cible = dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if abs((dt - cible).total_seconds()) <= 90 * 60:
            return h
    return dt.strftime("%H:%M")


def iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


pris = {}  # (jour, heure) -> description
avert = []
yt_vidiq = None

if a.vidiq:
    lignes = []
    for f in filter(None, (x.strip() for x in a.vidiq.split(","))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        lignes += d.get("destinations", d if isinstance(d, list) else [])
        if isinstance(d, dict) and d.get("nextCursor"):
            avert.append(f"{f} : nextCursor présent, il manque des pages (rappelle vidiq_social_post_list avec le curseur).")
    debut_q = maintenant.astimezone(tz_quota).replace(hour=0, minute=0, second=0, microsecond=0)
    fin_q = debut_q + timedelta(days=1)
    yt_vidiq = 0
    for r in lignes:
        st, plat = r.get("status"), r.get("platform")
        if st in INACTIFS:
            continue
        if plat in ("TIKTOK", "INSTAGRAM") and r.get("scheduledFor"):
            dt = iso(r["scheduledFor"]).astimezone(tz)
            cle = (dt.date().isoformat(), creneau(dt))
            txt = (r.get("text") or "").split("\n")[0][:60]
            pris.setdefault(cle, f"vidIQ {plat} {st} : {txt}")
        elif plat == "YOUTUBE":
            t = r.get("startedAt") or r.get("completedAt")
            if t and debut_q <= iso(t) < fin_q:
                yt_vidiq += 1
            elif not t and st in ("scheduled", "submitted", "inProgress"):
                yt_vidiq += 1  # envoi en attente : compte aussi
    source = "vidIQ (état réel)"
else:
    source = "journal seulement (ATTENTION : ne voit pas les posts faits hors routine ; passe --vidiq)"
    avert.append("Sans --vidiq, les créneaux et le quota YouTube peuvent être faux.")
    for s in filter(None, (x.strip() for x in a.occupes.split(","))):
        dt = iso(s).astimezone(tz)
        pris.setdefault((dt.date().isoformat(), creneau(dt)), "vidIQ (scheduledFor)")

# Journal : sert de repli pour les créneaux, et de minimum pour le quota YouTube.
yt_journal = 0
j = Path(cfg["dossiers"]["publications"])
if j.exists():
    for r in csv.DictReader(j.read_text(encoding="utf-8").splitlines(), delimiter=";"):
        if (r.get("statut") or "").strip() in ("erreur", "rejete", "annule"):
            continue
        if r.get("date") == maintenant.date().isoformat() and "envoye" in (r.get("youtube") or ""):
            yt_journal += 1
        if a.vidiq:
            continue
        txt = " ".join(r.get(k) or "" for k in ("tiktok", "youtube", "instagram"))
        m = re.search(r"(\d{4}-\d{2}-\d{2}) (\d{2}):(\d{2})", txt)
        if m:
            dt = datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}").replace(tzinfo=tz)
            pris.setdefault((m.group(1), creneau(dt)), f"journal : {r.get('streamer')} ({r.get('fichier')})")


def libres_du(jour):
    occ = sorted((h, s) for (d, h), s in pris.items() if d == jour)
    out = []
    for h in heures:
        if (jour, h) in pris:
            continue
        hh, mm = map(int, h.split(":"))
        dt = datetime.fromisoformat(jour).replace(hour=hh, minute=mm, tzinfo=tz)
        out.append({"jour": jour, "heure": h, "publish_at": dt.isoformat(),
                    "passe": dt <= maintenant + timedelta(minutes=10)})
    n = max(0, min(len(out), max_jour - len(occ)))
    return occ, out[:n]


occ, libres = libres_du(a.jour)
prochains = []
j0 = datetime.fromisoformat(a.jour).date()
for k in range(1, a.jours_suivants + 1):
    prochains += libres_du((j0 + timedelta(days=k)).isoformat())[1]

utilises = max(yt_vidiq or 0, yt_journal)
sortie({
    "jour": a.jour,
    "maintenant": maintenant.isoformat(timespec="minutes"),
    "source": source,
    "pris": [{"heure": h, "source": s} for h, s in occ],
    "libres": libres,
    "a_preparer": len(libres),
    "prochains_libres": prochains,
    "budget_youtube": max(0, QUOTA_YT - utilises),
    "youtube_utilises": {"vidiq": yt_vidiq, "journal": yt_journal},
    "avertissements": avert,
    "note": "budget_youtube = envois YouTube restants avant minuit heure du Pacifique (offre gratuite vidIQ : 3/jour).",
})
