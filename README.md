# UnskippedTV : routine de clips (cloud)

Version cloud de la routine « Clips du jour UnskippedTV » (avant : `D:\Video_Cliping` sur le PC).

- `ROUTINE.md` : ce que fait la tâche planifiée chaque jour (phase A : préparer, phase B : publier après ton « oui »).
- `config.json` : streamers autorisés (`actif: true`), réglages des clips, et `publication` (comptes vidIQ, heures 12 h / 17 h / 20 h).
- `scripts/` : Python (dont `reperes.py` pour choisir où couper) (yt-dlp, ffmpeg, faster-whisper). `setup.sh` installe les outils.
- `journal/` : clips déjà traités et publications (mis à jour par la tâche).
- `marque/`, `fonts/` : logo et police des sous-titres (Archivo Black, licence OFL).

Environnement cloud : « unskippedtv-clips » (réseau : Twitch, Kick, Hugging Face).
