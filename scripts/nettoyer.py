"""Libère de la place : vide sources/, supprime les fichiers donnés (--fichiers) et les clips restés dans a-valider plus de N jours."""
import argparse, shutil, tempfile, time
from pathlib import Path
from outils import charger_config, sortie, PROJET

ap = argparse.ArgumentParser()
ap.add_argument("--fichiers", nargs="*", default=[]); ap.add_argument("--jours", type=int, default=3)
a = ap.parse_args(); d = charger_config()["dossiers"]
taille = lambda: sum(p.stat().st_size for p in PROJET.rglob("*") if p.is_file() and ".git" not in p.parts)
avant, sup = taille(), []
cibles = [Path(f) for f in a.fichiers] + [p for p in Path(d["sources"]).glob("*") if p.name != ".gitkeep"]
cibles += [p for p in Path(d["a_valider"]).glob("*") if p.name != ".gitkeep" and p.stat().st_mtime < time.time() - a.jours * 86400]
for p in cibles:
    if p.is_file(): p.unlink(); sup.append(str(p))
for p in Path(tempfile.gettempdir()).glob("clip-*"): shutil.rmtree(p, ignore_errors=True)
sortie({"supprimes": len(sup), "libere_mo": round((avant - taille()) / 2**20, 1), "fichiers": sup})
