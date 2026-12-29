"""Lit les vues TikTok et YouTube depuis le cloud, sans Chrome ni crédits vidIQ.

- TikTok : `yt-dlp -j` sur chaque URL de post (vues, likes, commentaires, partages, durée).
- YouTube : la page publique https://www.youtube.com/@unskippedtv/shorts (id, titre et vues de chaque Short ;
  yt-dlp est bloqué par « confirm you're not a bot » depuis le cloud, la page de la chaîne ne l'est pas).
- Instagram : pas de lecture sans connexion ; voir ANALYSE.md étape 2.

Besoin des hôtes www.tiktok.com et www.youtube.com dans l'environnement cloud (ajoutés le 20 déc. 2026).
Usage : python3 scripts/stats_cloud.py --tiktok <url> [<url> ...] [--youtube] [--abonnes]
Sortie JSON : {"abonnes": {"tiktok", "youtube"}, "tiktok": {id: {...}}, "youtube": [{"id", "titre", "vues"}], "erreurs": [...]}
"""
import argparse, json, re, subprocess, urllib.request

p = argparse.ArgumentParser()
p.add_argument("--tiktok", nargs="*", default=[])
p.add_argument("--youtube", action="store_true")
p.add_argument("--chaine", default="https://www.youtube.com/@unskippedtv/shorts")
p.add_argument("--abonnes", action="store_true")
p.add_argument("--profil-tiktok", default="https://www.tiktok.com/@unskipped.tv")
a = p.parse_args()
res = {"tiktok": {}, "youtube": [], "erreurs": []}

for url in a.tiktok:
    r = subprocess.run(["yt-dlp", "--skip-download", "-j", url], capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
        res["tiktok"][str(d["id"])] = {k: d.get(c) for k, c in (("vues", "view_count"), ("likes", "like_count"),
                                       ("commentaires", "comment_count"), ("partages", "repost_count"),
                                       ("duree_s", "duration"))}
    except Exception:
        res["erreurs"].append(f"TikTok {url} : " + (r.stderr.strip().splitlines() or ["pas de sortie"])[-1][:200])

if a.youtube:
    try:
        req = urllib.request.Request(a.chaine, headers={"Accept-Language": "en", "User-Agent": "Mozilla/5.0"})
        h = urllib.request.urlopen(req, timeout=60).read().decode("utf8", "ignore")
        for bloc in h.split('"entityId":"shorts-shelf-item-')[1:]:
            vid = bloc[:11]
            t = re.search(r'"accessibilityText":"((?:[^"\\]|\\.)*?), ([\d,.]+K?|No) views? - play Short"', bloc)
            if not t:
                continue
            titre, vues = t.groups()
            vues = 0 if vues == "No" else (int(float(vues[:-1]) * 1000) if vues.endswith("K") else int(vues.replace(",", "")))
            res["youtube"].append({"id": vid, "titre": json.loads(f'"{titre}"'), "vues": vues})
        if not res["youtube"]:
            res["erreurs"].append("YouTube : aucune vue trouvée sur la page de la chaîne")
    except Exception as e:
        res["erreurs"].append(f"YouTube : {e}"[:200])

if a.abonnes:
    res["abonnes"] = {}
    for nom, url, motif in (("tiktok", a.profil_tiktok, r'"followerCount":(\d+)'),
                            ("youtube", a.chaine, r'"([\d.,]+[KM]?|No) subscribers?[",]')):
        try:
            req = urllib.request.Request(url, headers={"Accept-Language": "en", "User-Agent": "Mozilla/5.0"})
            m = re.search(motif, urllib.request.urlopen(req, timeout=60).read().decode("utf8", "ignore"))
            if m: res["abonnes"][nom] = m[1]
            else: res["erreurs"].append(f"Abonnés {nom} : introuvables sur la page")
        except Exception as e:
            res["erreurs"].append(f"Abonnés {nom} : {e}"[:200])

print(json.dumps(res, ensure_ascii=False, indent=1))
