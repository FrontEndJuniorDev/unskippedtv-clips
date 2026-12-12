# Clips du jour UnskippedTV (version cloud)

Cette routine tourne dans une session Claude dans le cloud (PC éteint possible). Racine : ce dépôt.
Tout le texte affiché à l'utilisateur est en **français**. Les titres/légendes des posts sont en **anglais**.

## 0. Préparer
- `bash setup.sh` (installe yt-dlp et faster-whisper ; ffmpeg est déjà là).
- Lis `config.json` : `clips_par_jour`, `candidats_max`, durées, `vues_min`, `themes_exclus`, `streamers`, et `publication` (comptes, heures, réglages).
- Les scripts sont dans `scripts/` et renvoient du JSON : `python3 scripts/<script>.py <args>`.
- Si un script échoue avec un hôte refusé par le réseau, note l'hôte exact dans le résumé (l'utilisateur l'ajoutera à l'environnement « unskippedtv-clips ») et continue avec le reste.

## Phase A : préparer (aucune publication)
1. `python3 scripts/lister_clips.py --periode 24hr`. Garde au plus `candidats_max` candidats (priorité aux clips du jour, puis aux clips `tendance`) : vues ≥ `vues_min`, durée entre `duree_min_s` et `duree_max_s`, rien lié à `themes_exclus`, au plus 2 par streamer, règles de campagne respectées. **Jamais un streamer absent de la liste ou `actif: false`.**
1b. S'il reste moins de `clips_par_jour` bons candidats, relance avec `--periode 7d` : seuls les clips en tendance (≥ `fraicheur.vues_tendance` vues) en sortent.
2. Mode VOD (si `vod.actif` et moins de `vod.si_moins_de_clips` bons candidats) : `python3 scripts/vod_transcrire.py --chaine <chaine> --heures-max <vod.heures_max_a_transcrire>`, lis le `.srt`, choisis des moments forts de 15 à 45 s, puis `telecharger.py --url <vod_url> --nom <nom> --debut <s> --fin <s>` (2 s de marge). Id journal : `<vod_id>@<debut>`.
3. Télécharger : `python3 scripts/telecharger.py --url <url> --nom <streamer>-<AAAAMMJJ>-<n>`.
4. Regarder chaque source : `ffmpeg -hide_banner -loglevel error -y -i <source> -vf "fps=10/<durée>,scale=216:-1,tile=5x2" -frames:v 1 /tmp/planche.jpg` puis Read. Écarte ce qui est vide, noir ou contraire aux règles. Garde les `clips_par_jour` meilleurs.
5. Monter : `python3 scripts/faire_clip.py --source <src> --sortie clips/a-valider/<nom>.mp4 --credit "twitch.tv/<chaine>" [--debut s --fin s] [--mots-cles "a,b"]`. Vérifie une image du rendu (sous-titres lisibles, pas de texte inventé sur de la musique ; sinon refais avec `--sans-sous-titres`).
6. Fiche `clips/a-valider/<nom>.json` : `{ "id", "streamer", "chaine", "plateforme", "url_source", "vues_source", "titre_youtube" (≤100 car., finit par #shorts), "legende" (accroche + "🎥 twitch.tv/<chaine>" + 3 à 6 hashtags), "pourquoi" }`.
7. Aperçu : envoie chaque clip à vidIQ avec `vidiq_video_upload` (`localFile` : chemin absolu, taille exacte `stat -c %s`, `video/mp4`), lance la commande renvoyée, rappelle avec `uploadId` jusqu'à « ready ». Garde `uploadId` et `videoUrl` dans la fiche. **Ne crée aucun brouillon, ne publie rien.**
8. Journal : ajoute `date;id;streamer;propose` à `journal/clips-traites.csv`.
9. `python3 scripts/nettoyer.py` (vide `sources/`).
10. Commit + push des journaux : `git add journal && git commit -m "Clips du jour <date> : proposés" && git push`.
11. Montrer les clips : copie chaque `.mp4` (et sa fiche `.json`) dans `/mnt/project-files/unskippedtv/<AAAA-MM-JJ>/` et joins chaque `.mp4` à ton message de résumé (`post_message` avec `attached_outputs`, kind `file`) pour que l'utilisateur les regarde directement dans la conversation. Si l'envoi du fichier échoue, donne au moins le lien `videoUrl` de vidIQ.
12. Résumé (en français) : tableau clip / streamer / durée / titre proposé / légende / lien `videoUrl` pour regarder / créneau prévu (`publication.heures_publication`, fuseau `publication.fuseau`, sans deux clips à la même heure, au plus `publication.max_par_jour` par jour). Ajoute les streamers populaires hors liste en suggestion. Termine par : « Réponds oui pour tout publier, ou dis lesquels garder / quels textes changer. » S'il n'y a aucun clip, dis pourquoi.

## Phase B : quand l'utilisateur répond
Après publication, supprime aussi les copies dans `/mnt/project-files/unskippedtv/<date>/`.
**Sans un « oui » clair sur ce tableau, rien n'est publié.** Ce « oui » vaut validation : ne la redemande pas.
1. Clips refusés : `python3 scripts/nettoyer.py --fichiers <mp4> <json>` ; journal `rejete`.
2. Clips gardés : `vidiq_social_account_list` (`canPublishOnly: true`), vérifie que les comptes de `publication.comptes` sont là (sinon propose de reconnecter, ne contourne pas).
3. Un brouillon par clip : `vidiq_social_post_draft_create` avec `media: [{type:"video", id:<uploadId>}]`, `text` = légende ; YOUTUBE : `title`, `text`, `privacyStatus`, `tags` ; TIKTOK : `privacyLevel`, `allowComment`, `musicUsageConfirmed` (depuis `publication.reglages_createur`) ; INSTAGRAM : rien de plus ; `publishAt` = créneau validé. Erreur de destination → `vidiq_social_post_draft_update` sur le même `postId`.
4. `vidiq_social_post_publish` (postId + revision), puis `vidiq_social_post_status` (attendre ~10 s si `inProgress`). Jamais de republication d'une destination déjà `completed` ou en cours. Jamais X. Jamais `brandContent` ni `isAiGenerated`.
5. Journal : `journal/publications.csv` (`date;fichier;streamer;postId;tiktok;youtube;instagram;statut;liens`) et `publie`/`erreur` dans `clips-traites.csv`. Supprime les `.mp4`/`.json` publiés, `nettoyer.py`, puis commit + push des journaux.
6. Résumé final avec les liens des posts.

## Règles
- **Fraîcheur** : on ne publie que des moments du jour même (clip créé il y a moins de `fraicheur.age_max_h` h, VOD de moins de `fraicheur.vod_age_max_h` h) ou en tendance (≥ `fraicheur.vues_tendance` vues). `lister_clips.py` filtre déjà et donne `age_h` et `tendance` : ne garde jamais un clip plus vieux qui n'est pas en tendance. En phase B, si un clip validé a plus de 48 h au moment de publier, signale-le avant.
- Streamers de la liste autorisée seulement (`actif: true` dans `config.json`). Kai Cenat, Jynxzi et CaseOh y sont sans autorisation de leur part : l'utilisateur l'a choisi le 2026-12-12 en connaissant le risque de réclamation de droits d'auteur. Ne les refuse pas pour cette raison. Pas de gambling, contenu sexuel, doxxing, drame sur des mineurs. Toujours créditer.
- Jamais de VOD entière : audio seulement pour la transcription, puis uniquement les passages choisis.
- Erreur d'un outil : continue avec les autres clips et signale-la.
