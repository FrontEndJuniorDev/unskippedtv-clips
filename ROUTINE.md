# Clips du jour UnskippedTV (version cloud)

Cette routine tourne dans une session Claude dans le cloud (PC éteint possible). Racine : ce dépôt.
Tout le texte affiché à l'utilisateur est en **français**. Les titres/légendes des posts sont en **anglais**.

## 0. Préparer
- `bash setup.sh` (installe yt-dlp et faster-whisper ; ffmpeg est déjà là).
- Lis `config.json` : `clips_par_jour`, `candidats_max`, durées, `vues_min`, `themes_exclus`, `streamers`, et `publication` (comptes, heures, réglages).
- Les scripts sont dans `scripts/` et renvoient du JSON : `python3 scripts/<script>.py <args>`.
- **Journaux** : `python3 scripts/journaux.py` (au début de la phase A **et** de la phase B). Chaque exécution pousse ses journaux sur sa propre branche de session, pas sur `main` : ce script fusionne `main` et toutes les branches `claude/*` dans `journal/`, sinon on reproposerait des clips déjà faits et on verrait des créneaux pris comme libres.
- Si un script échoue avec un hôte refusé par le réseau, note l'hôte exact dans le résumé (l'utilisateur l'ajoutera à l'environnement « unskippedtv-clips ») et continue avec le reste.

## Phase A : préparer (aucune publication)
**But : chaque jour a exactement 3 clips publiés, à 12:00, 17:00 et 20:00 (heure de Toronto), sans trou.** Chaque exécution remplit les créneaux libres de **son propre jour**, pas les suivants.
0. Créneaux du jour : `vidiq_social_post_list` (platforms `["TIKTOK"]`, from = aujourd'hui 00:00, to = demain 00:00, fuseau `publication.fuseau`) ; note les `scheduledFor` des posts `scheduled`, `completed`, `inProgress` ou `submitted`. Puis `python3 scripts/creneaux.py --occupes "<scheduledFor séparés par des virgules>"`. Le nombre de clips à préparer est `a_preparer` (créneaux libres du jour) : vise exactement ce nombre, plus 1 ou 2 de réserve dans le tableau au cas où l'utilisateur en refuse. Si `a_preparer` vaut 0, la journée est déjà complète : dis-le en une phrase, montre les 3 créneaux pris et arrête-toi (aucun clip préparé, rien publié).
1. `python3 scripts/lister_clips.py --periode 24hr`. Garde au plus `candidats_max` candidats (priorité aux clips du jour, puis aux clips `tendance`) : vues ≥ `vues_min`, durée entre `duree_min_s` et `duree_max_s`, rien lié à `themes_exclus`, au plus 2 par streamer, règles de campagne respectées. **Jamais un streamer absent de la liste ou `actif: false`.**
1b. S'il reste moins de `a_preparer` bons candidats, relance avec `--periode 7d` : seuls les clips en tendance (≥ `fraicheur.vues_tendance` vues) en sortent.
2. Mode VOD (si `vod.actif` et moins de `vod.si_moins_de_clips` bons candidats) : `python3 scripts/vod_transcrire.py --chaine <chaine> --heures-max <vod.heures_max_a_transcrire>`, lis le `.srt`, choisis des moments forts de 15 à 45 s, puis `telecharger.py --url <vod_url> --nom <nom> --debut <s> --fin <s>` (2 s de marge). Id journal : `<vod_id>@<debut>`.
3. Télécharger : `python3 scripts/telecharger.py --url <url> --nom <streamer>-<AAAAMMJJ>-<n>`.
4. Regarder chaque source : `ffmpeg -hide_banner -loglevel error -y -i <source> -vf "fps=10/<durée>,scale=216:-1,tile=5x2" -frames:v 1 /tmp/planche.jpg` puis Read. Écarte ce qui est vide, noir ou contraire aux règles. Garde les `a_preparer` meilleurs (plus la réserve).
5. Monter : `python3 scripts/faire_clip.py --source <src> --sortie clips/a-valider/<nom>.mp4 --credit "twitch.tv/<chaine>" [--debut s --fin s] [--mots-cles "a,b"]`. Vérifie une image du rendu (sous-titres lisibles, pas de texte inventé sur de la musique ; sinon refais avec `--sans-sous-titres`).
6. Fiche `clips/a-valider/<nom>.json` : `{ "id", "streamer", "chaine", "plateforme", "url_source", "vues_source", "titre_youtube" (≤100 car., finit par #shorts), "legende" (accroche + "🎥 twitch.tv/<chaine>" + 3 à 6 hashtags), "pourquoi" }`.
7. Aperçu : envoie chaque clip à vidIQ avec `vidiq_video_upload` (`localFile` : chemin absolu, taille exacte `stat -c %s`, `video/mp4`), lance la commande renvoyée, rappelle avec `uploadId` jusqu'à « ready ». Garde `uploadId` et `videoUrl` dans la fiche. **Ne crée aucun brouillon, ne publie rien.**
8. Journal : ajoute `date;id;streamer;propose` à `journal/clips-traites.csv`.
9. `python3 scripts/nettoyer.py` (vide `sources/`).
10. Commit + push des journaux : `git add journal && git commit -m "Clips du jour <date> : proposés" && git push`.
11. Montrer les clips : copie chaque `.mp4` (et sa fiche `.json`) dans `/mnt/project-files/unskippedtv/<AAAA-MM-JJ>/` et joins chaque `.mp4` à ton message de résumé (`post_message` avec `attached_outputs`, kind `file`) pour que l'utilisateur les regarde directement dans la conversation. Si l'envoi du fichier échoue, donne au moins le lien `videoUrl` de vidIQ.
12. Résumé (en français) : tableau clip / streamer / durée / titre proposé / légende / lien `videoUrl` pour regarder / créneau prévu = un des `libres` donnés par `creneaux.py` (aujourd'hui, jamais un autre jour ; la réserve est marquée « réserve »). Rappelle que la journée doit avoir 3 clips et indique les créneaux déjà pris. Demande de répondre avant 12:00 pour garder le créneau de midi (après, le clip part dès la validation, toujours le jour même). Ajoute les streamers populaires hors liste en suggestion. Termine par : « Réponds oui pour tout publier, ou dis lesquels garder / quels textes changer. » S'il n'y a aucun clip, dis pourquoi.

## Phase B : quand l'utilisateur répond
Après publication, supprime aussi les copies dans `/mnt/project-files/unskippedtv/<date>/`.
**Sans un « oui » clair sur ce tableau, rien n'est publié.** Ce « oui » vaut validation : ne la redemande pas.
0. Relance `python3 scripts/journaux.py`, puis `vidiq_social_post_list` + `python3 scripts/creneaux.py --occupes ...` (comme en phase A étape 0) : un autre fil a pu prendre des créneaux entre-temps. Attribue les clips gardés aux `libres` du jour, dans l'ordre (les clips de réserve ne servent que si un clip principal est refusé). Créneau dont l'heure est passée (`passe: true`) : publie maintenant (`publishAt` dans 10 min), toujours aujourd'hui, au lieu de décaler au lendemain. Ne mets jamais plus de `publication.max_par_jour` clips le même jour ni deux à la même heure. Ne dépasse pas `budget_youtube` (3 envois YouTube par jour sur l'offre gratuite vidIQ) ; s'il en manque, publie les autres sur TikTok et Instagram seulement et dis-le. Si la validation arrive après minuit, le jour visé devient le nouveau jour : relance `creneaux.py` et prends ses créneaux libres.
1. Clips refusés : `python3 scripts/nettoyer.py --fichiers <mp4> <json>` ; journal `rejete`.
2. Clips gardés : `vidiq_social_account_list` (`canPublishOnly: true`), vérifie que les comptes de `publication.comptes` sont là (sinon propose de reconnecter, ne contourne pas).
3. Un brouillon par clip : `vidiq_social_post_draft_create` avec `media: [{type:"video", id:<uploadId>}]`, `text` = légende ; YOUTUBE : `title`, `text`, `privacyStatus`, `tags` ; TIKTOK : `privacyLevel`, `allowComment`, `musicUsageConfirmed` (depuis `publication.reglages_createur`) ; INSTAGRAM : rien de plus ; `publishAt` = créneau validé. Erreur de destination → `vidiq_social_post_draft_update` sur le même `postId`.
4. `vidiq_social_post_publish` (postId + revision), puis `vidiq_social_post_status` (attendre ~10 s si `inProgress`). Jamais de republication d'une destination déjà `completed` ou en cours. Jamais X. Jamais `brandContent` ni `isAiGenerated`.
5. Journal : `journal/publications.csv` (`date;fichier;streamer;postId;tiktok;youtube;instagram;statut;liens`, avec le créneau écrit `programme AAAA-MM-JJ HH:MM` dans les colonnes de plateforme, comme les lignes existantes, pour que `creneaux.py` le compte) et `publie`/`erreur` dans `clips-traites.csv`. Supprime les `.mp4`/`.json` publiés, `nettoyer.py`, puis commit + push des journaux.
6. Résumé final avec les liens des posts et l'état de la journée (ex. « 14 déc. : 3/3 créneaux remplis »). S'il manque encore un créneau aujourd'hui (clip refusé sans réserve), dis-le clairement.

## Règles
- **Fraîcheur** : on ne publie que des moments du jour même (clip créé il y a moins de `fraicheur.age_max_h` h, VOD de moins de `fraicheur.vod_age_max_h` h) ou en tendance (≥ `fraicheur.vues_tendance` vues). `lister_clips.py` filtre déjà et donne `age_h` et `tendance` : ne garde jamais un clip plus vieux qui n'est pas en tendance. En phase B, si un clip validé a plus de 48 h au moment de publier, signale-le avant.
- Streamers de la liste autorisée seulement (`actif: true` dans `config.json`). Kai Cenat, Jynxzi et CaseOh y sont sans autorisation de leur part : l'utilisateur l'a choisi le 2026-12-12 en connaissant le risque de réclamation de droits d'auteur. Ne les refuse pas pour cette raison. Pas de gambling, contenu sexuel, doxxing, drame sur des mineurs. Toujours créditer.
- Jamais de VOD entière : audio seulement pour la transcription, puis uniquement les passages choisis.
- Erreur d'un outil : continue avec les autres clips et signale-la.
