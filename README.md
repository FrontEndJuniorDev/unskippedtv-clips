# UnskippedTV : routine de clips (cloud)

Version cloud de la routine « Clips du jour UnskippedTV » (avant : `D:\Video_Cliping` sur le PC).

- `ROUTINE.md` : ce que fait la tâche « Clips du jour » (8 h 50) : préparer, valider seule les clips avec la grille de l'étape 11c, puis publier (phase B). `validation.autonome: false` dans `config.json` remet le « oui » quotidien.
- `ANALYSE.md` : ce que fait la tâche « Analyse 24 h » (8 h 30) : lire les stats, puis appliquer elle-même dans Notion les règles et la répartition des créneaux que les chiffres justifient (avec garde-fous), et dire ce qui a changé.
- `config.json` : streamers autorisés (`actif: true`), réglages des clips, et `publication` (comptes vidIQ, heures par défaut 14 h / 17 h / 20 h ; le tableau Notion « 🕐 Heures de publication » passe avant).
- `scripts/` : Python (dont `reperes.py` pour choisir où couper) (yt-dlp, ffmpeg, faster-whisper). `setup.sh` installe les outils.
- `journal/` : clips déjà traités et publications (mis à jour par la tâche).
- `marque/`, `fonts/` : logo et police des sous-titres (Archivo Black, licence OFL).

Environnement cloud : « unskippedtv-clips » (réseau : Twitch, Kick, Hugging Face).
