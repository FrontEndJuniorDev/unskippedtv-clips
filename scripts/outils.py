"""Chemins et outils partagés par les scripts (version Linux / cloud)."""
import json, os, shutil, subprocess, sys
from pathlib import Path

PROJET = Path(os.environ.get("UTV_PROJET", Path(__file__).resolve().parent.parent))
CONFIG = PROJET / "config.json"
FONTS = PROJET / "fonts"
LOGO = PROJET / "marque" / "logo-A-U-play.png"

def charger_config():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    d = cfg["dossiers"]
    for k, v in d.items():
        d[k] = str((PROJET / v).resolve())
    return cfg

def outil(nom):
    p = shutil.which(nom)
    if not p:
        raise SystemExit(json.dumps({"ok": False, "erreur": f"{nom} introuvable (lancer setup.sh)"}))
    return p

def yt_dlp():
    p = shutil.which("yt-dlp")
    return [p] if p else [sys.executable, "-m", "yt_dlp"]

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def sortie(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))

def police_gras():
    for p in ["/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if Path(p).exists():
            return p
    return str(FONTS / "ArchivoBlack-Regular.ttf")

_modele = None
def whisper(fichier_wav, langue=None, mots=False):
    """Transcrit avec faster-whisper (CPU). Renvoie une liste de segments (et mots si demandé)."""
    global _modele
    from faster_whisper import WhisperModel
    if _modele is None:
        nom = os.environ.get("UTV_WHISPER_MODEL", "small")
        _modele = WhisperModel(nom, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    segs, _ = _modele.transcribe(str(fichier_wav), language=None if langue in (None, "auto") else langue,
                                 word_timestamps=mots, vad_filter=True)
    return list(segs)
