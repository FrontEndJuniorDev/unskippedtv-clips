"""Clips les plus vus des dernières 24 h (ou 7 j) pour chaque streamer actif. JSON trié par vues, sans les clips déjà traités."""
import argparse, json, time, urllib.request
from datetime import datetime
from pathlib import Path
from outils import charger_config, yt_dlp, run, sortie

ap = argparse.ArgumentParser()
ap.add_argument("--periode", choices=["24hr", "7d"], default="24hr")
ap.add_argument("--par-streamer", type=int, default=10)
ap.add_argument("--tous", action="store_true", help="avec --periode 7d : garde aussi les clips sous vues_tendance (pour juger la tendance du moment)")
a = ap.parse_args()
cfg = charger_config()
fr = cfg.get("fraicheur", {"age_max_h": 24, "vues_tendance": 1000})

deja = set()
j = Path(cfg["dossiers"]["clips_traites"])
if j.exists():
    for l in j.read_text(encoding="utf-8").splitlines()[1:]:
        p = l.split(";")
        if len(p) > 1: deja.add(p[1])

def ages_moments(urls):
    """Âge réel du moment (h) = date du live + position dans la VOD. La date de création du clip ne suffit pas :
    des spectateurs découpent encore de vieux lives (24 déc. 2026 : clips IShowSpeed « du jour » tirés de lives d'octobre)."""
    ages = {}
    for i in range(0, len(urls), 20):
        lot = urls[i:i + 20]
        corps = [{"query": "query($s:ID!){clip(slug:$s){videoOffsetSeconds video{createdAt}}}",
                  "variables": {"s": u.rstrip("/").split("/")[-1]}} for u in lot]
        req = urllib.request.Request("https://gql.twitch.tv/gql", json.dumps(corps).encode(),
                                     {"Client-ID": "ue6666qo983tsx6so1t0vnawi233wa", "Content-Type": "application/json"})
        for u, rep in zip(lot, json.load(urllib.request.urlopen(req, timeout=30))):
            c = (rep.get("data") or {}).get("clip") or {}
            debut = (c.get("video") or {}).get("createdAt")
            if debut:
                t = datetime.fromisoformat(debut.replace("Z", "+00:00")).timestamp() + (c.get("videoOffsetSeconds") or 0)
                ages[u] = round((time.time() - t) / 3600, 1)
    return ages

res, err = [], []
for s in [s for s in cfg["streamers"] if s.get("actif")]:
    if s["plateforme"] == "twitch":
        url = f"https://www.twitch.tv/{s['chaine']}/clips?filter=clips&range={a.periode}"
    elif s["plateforme"] == "kick":
        url = f"https://kick.com/{s['chaine']}/clips"
    else:
        err.append(f"{s['nom']} : plateforme {s['plateforme']} non gérée pour les clips"); continue
    r = run(yt_dlp() + ["--flat-playlist", "-J", "--playlist-end", str(a.par_streamer), url])
    if r.returncode != 0 or not r.stdout.strip():
        err.append(f"{s['nom']} : {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'aucune réponse'}"); continue
    for e in json.loads(r.stdout).get("entries") or []:
        cid = f"{s['plateforme']}:{e.get('id')}"
        if cid in deja: continue
        ts = e.get("timestamp") or e.get("release_timestamp")
        age_h = round((time.time() - ts) / 3600, 1) if ts else None
        vues = int(e.get("view_count") or 0)
        # Du jour même (age_max_h) ou en tendance (vues_tendance). Âge inconnu : la période 24hr de Twitch fait foi.
        if not a.tous:
            if age_h is not None and age_h > fr["age_max_h"] and vues < fr["vues_tendance"]: continue
            if a.periode == "7d" and age_h is None and vues < fr["vues_tendance"]: continue  # sur 7 j : tendance seulement
        res.append({"id": cid, "streamer": s["nom"], "chaine": s["chaine"], "plateforme": s["plateforme"],
                    "titre": e.get("title"), "vues": vues, "age_h": age_h, "tendance": vues >= fr["vues_tendance"], "duree": e.get("duration"),
                    "url": e.get("url") or e.get("webpage_url")})
try:
    ages = ages_moments([c["url"] for c in res if c["plateforme"] == "twitch"])
except Exception as e:
    ages = {}; err.append(f"date réelle des lives illisible ({e}) : vérifie-la à la main avant de valider")
for c in res:
    c["age_moment_h"] = ages.get(c["url"])  # None : live supprimé ou date inconnue
max_h = fr["vod_age_max_h"] if a.periode == "24hr" and not a.tous else 7 * 24
vieux = [c for c in res if c["age_moment_h"] is not None and c["age_moment_h"] > (7 * 24 if c["tendance"] else max_h)]
res = [c for c in res if c not in vieux]
sortie({"vieux_lives_ecartes": len(vieux), "clips": sorted(res, key=lambda x: -x["vues"]), "erreurs": err})
