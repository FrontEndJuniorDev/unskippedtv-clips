"""Fusionne les journaux de main et de toutes les branches claude/* du dépôt distant.

Chaque exécution dans le cloud pousse ses journaux sur sa propre branche de session, pas sur main.
Sans cette fusion, l'exécution suivante ne voit pas ce qui a déjà été proposé ou programmé
(doublons, créneaux comptés comme libres). Lancer au début de chaque phase (étape 0 de ROUTINE.md).
Sortie JSON : nombre de lignes par journal et branches lues.
"""
import subprocess
from pathlib import Path
from outils import charger_config, sortie, PROJET

def git(*args):
    return subprocess.run(["git", "-C", str(PROJET), *args], capture_output=True, text=True)

cfg = charger_config()
err = []
f = git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main",
        "+refs/heads/claude/*:refs/remotes/origin/claude/*")
if f.returncode != 0:
    err.append("git fetch : " + (f.stderr.strip().splitlines() or ["échec"])[-1])
refs = [r for r in git("for-each-ref", "--format=%(refname)", "refs/remotes/origin/").stdout.split()
        if r.endswith("/main") or "/claude/" in r]

res = {}
for cle in ("clips_traites", "publications", "accroches"):
    if cle not in cfg["dossiers"]:
        continue
    chemin = Path(cfg["dossiers"][cle])
    rel = chemin.relative_to(PROJET).as_posix()
    entete, lignes, vues = None, [], set()
    sources = [chemin.read_text(encoding="utf-8")] if chemin.exists() else []
    for r in refs:
        s = git("show", f"{r}:{rel}")
        if s.returncode == 0:
            sources.append(s.stdout)
    for texte in sources:
        ls = [l for l in texte.splitlines() if l.strip()]
        if not ls:
            continue
        entete = entete or ls[0]
        for l in ls[1:]:
            if l not in vues:
                vues.add(l); lignes.append(l)
    if entete:
        # Tri stable par date (1re colonne) : l'ordre d'origine est gardé pour un même jour.
        lignes.sort(key=lambda l: l.split(";", 1)[0])
        chemin.write_text("\n".join([entete] + lignes) + "\n", encoding="utf-8")
    res[cle] = len(lignes)
sortie({"ok": not err, "lignes": res, "branches_lues": len(refs), "erreurs": err})
