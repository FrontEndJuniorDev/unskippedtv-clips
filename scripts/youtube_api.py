"""YouTube via l'API officielle (YouTube Data API v3), depuis le cloud, sans Chrome.

Besoin des variables d'environnement YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
(autorisation donnée une fois par l'utilisateur sur la chaîne UnskippedTV, portée youtube.force-ssl).

Usage :
  python3 scripts/youtube_api.py verifier                 # dit si l'accès marche et à quelle chaîne
  python3 scripts/youtube_api.py stats <id> [<id> ...]    # vues, likes, commentaires, date, durée
  python3 scripts/youtube_api.py supprimer <id> [<id> ...]  # suppression DÉFINITIVE (seulement 5f/5g d'ANALYSE.md)
Sortie JSON. Code 2 si les variables manquent (repli : Chrome, voir ANALYSE.md).
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

API = "https://www.googleapis.com/youtube/v3/"


def jeton():
    v = {k: os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    manque = [k for k, x in v.items() if not x]
    if manque:
        print(json.dumps({"ok": False, "erreur": "variables manquantes : " + ", ".join(manque)}, ensure_ascii=False))
        sys.exit(2)
    corps = urllib.parse.urlencode({"client_id": v["YT_CLIENT_ID"], "client_secret": v["YT_CLIENT_SECRET"],
                                    "refresh_token": v["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", corps, timeout=30) as r:
        return json.load(r)["access_token"]


def appel(tok, chemin, params, methode="GET"):
    req = urllib.request.Request(API + chemin + "?" + urllib.parse.urlencode(params), method=methode,
                                 headers={"Authorization": "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read()
        return json.loads(txt) if txt else {}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("verifier", "stats", "supprimer"):
        print(__doc__)
        sys.exit(1)
    cmd, ids = sys.argv[1], sys.argv[2:]
    try:
        tok = jeton()
        if cmd == "verifier":
            c = appel(tok, "channels", {"part": "snippet", "mine": "true"}).get("items", [])
            res = {"ok": bool(c), "chaines": [{"id": x["id"], "titre": x["snippet"]["title"],
                                                "handle": x["snippet"].get("customUrl")} for x in c]}
        elif cmd == "stats":
            res = {"ok": True, "videos": {}}
            for i in range(0, len(ids), 50):
                d = appel(tok, "videos", {"part": "statistics,snippet,contentDetails", "id": ",".join(ids[i:i + 50])})
                for x in d.get("items", []):
                    s = x.get("statistics", {})
                    res["videos"][x["id"]] = {"titre": x["snippet"]["title"], "publie": x["snippet"]["publishedAt"],
                                              "duree": x["contentDetails"].get("duration"),
                                              "vues": int(s["viewCount"]) if "viewCount" in s else None,
                                              "likes": int(s["likeCount"]) if "likeCount" in s else None,
                                              "commentaires": int(s["commentCount"]) if "commentCount" in s else None}
            res["introuvables"] = [i for i in ids if i not in res["videos"]]
        else:
            res = {"ok": True, "supprimes": [], "erreurs": []}
            for i in ids:
                try:
                    appel(tok, "videos", {"id": i}, "DELETE")
                    res["supprimes"].append(i)
                except urllib.error.HTTPError as e:
                    res["erreurs"].append(f"{i} : HTTP {e.code} {e.read()[:200].decode('utf8', 'ignore')}")
            res["ok"] = not res["erreurs"]
    except urllib.error.HTTPError as e:
        res = {"ok": False, "erreur": f"HTTP {e.code} {e.read()[:300].decode('utf8', 'ignore')}"}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res.get("ok") else 1)


if __name__ == "__main__":
    main()
