# Analyse 24 h UnskippedTV (version autonome)

Routine quotidienne de 8 h 30 (heure de Toronto), avant « Clips du jour » (8 h 50). Tout le texte affiché à l'utilisateur est en **français**.
Chaîne de clips : TikTok @unskipped.tv, YouTube @unskippedtv, Instagram @unskippedtv, publiée via vidIQ.

**Le but n'est pas un rapport : c'est que les prochains clips soient meilleurs.** Le 18 déc. 2026, l'utilisateur a redit : « apprends et applique les changements toi-même pour évoluer » ; les heures de publication font désormais partie de ce que tu changes seul (5e). Depuis le 16 déc. 2026, l'utilisateur veut que Claude analyse **et applique lui-même** ses conclusions, sans lui demander de valider. Tu appliques donc directement, dans Notion, les règles et la répartition des créneaux que les chiffres justifient (voir « Ce que tu peux changer seul »). La routine « Clips du jour » les lit 20 minutes plus tard et les suit. Le rapport final dit ce qui a changé, pour que l'utilisateur le voie.

**Plateformes en LECTURE SEULE** : ne publie et ne modifie aucun post. Les seules suppressions permises sont celles de 5g (seul) et de 5f (après une carte de décision).

## 1. Quels clips
`vidiq_social_post_list` (sans filtre de plateforme, statut completed, suis `nextCursor`). Garde les posts publiés il y a 24 à 48 h (fenêtre « 24h ») et ceux publiés il y a 7 à 8 jours (fenêtre « 7j »). La routine tourne chaque jour, donc chaque post est lu une fois par fenêtre. Pour les médianes, prends tous les posts de la chaîne publiés il y a plus de 24 h. Rien à analyser : dis-le en une ligne et arrête-toi (ne change rien).

## 2. Chiffres
- **D'abord, gratuit et sans Chrome** (depuis le 20 déc. 2026, l'environnement cloud autorise www.tiktok.com et www.youtube.com) : `bash setup.sh` puis `python3 scripts/stats_cloud.py --youtube --abonnes --tiktok <toutes les URL TikTok>`. TikTok : vues, likes, commentaires, partages, durée de chaque post (yt-dlp). YouTube : vues de chaque Short lues sur la page publique de la chaîne (id, titre, vues ; les ~30 plus récents). Ça marche même PC éteint. Ce qui manque alors : le temps moyen et le % regardé TikTok, l'alerte « not eligible for the For You feed », et tout Instagram.
- **Instagram** : UN appel `vidiq_instagram_my_post_analytics` (détails à la ligne Instagram ci-dessous, 5 crédits : l'offre gratuite de 150 crédits par mois couvre un appel par jour si c'est le seul appel payant de l'analyse ; n'appelle plus les outils vidIQ YouTube et TikTok quand `stats_cloud.py` a répondu).
- **Si un chiffre manque encore** (crédits vidIQ épuisés, erreur « Not enough credits », ou `stats_cloud.py` en erreur) : lis-le dans le Chrome de l'utilisateur (outils Claude in Chrome, n'importe quel navigateur connecté, seulement si son PC est allumé). TikTok : `https://www.tiktok.com/tiktokstudio/analytics/<platformPostId>` (temps moyen, % regardé jusqu'au bout, seconde où les spectateurs partent, alerte « not eligible for the For You feed ») ; Instagram : vues seulement, sur la grille `https://www.instagram.com/unskippedtv/reels/` (texte des liens `a[href*="/reel/"]`) ; YouTube : texte de `https://www.youtube.com/@unskippedtv/shorts`. Ouvre ton propre onglet, lecture seule, ferme-le à la fin. Chrome absent : analyse avec les chiffres que tu as (TikTok et YouTube suffisent pour les règles et la répartition sur ces plateformes) et dis dans le rapport ce qui manque ; ne conclus rien sur Instagram ce jour-là.
- Instagram : UN SEUL appel `vidiq_instagram_my_post_analytics` (platformAccountId 40410917638551354 ; sans ids avec `limit` 20, il renvoie tous les Reels, ce qui donne aussi les médianes) : vues, reach, likes, commentaires, partages, enregistrements, temps moyen, % regardé, taux de skip.
- YouTube `publishedAt` = l'heure du créneau programmé, pas l'heure d'envoi.
- Une métrique absente n'est pas un zéro. TikTok completed avec 0 vue après 24 h : le post est peut-être resté dans la boîte de réception TikTok ou limité pour un son sous droits d'auteur ; signale-le au lieu de conclure que le clip est mauvais.

## 3. Contexte
Lis la page Notion UnskippedTV (id `434b89b0-3b80-81a5-94ee-cbe649ea3605`), sections « 📤 Publications » et « 📈 Apprentissages » (dont « 🎯 Répartition des créneaux » et « 🗒️ Journal des changements »). Pour la durée, le titre et la légende d'un clip : `vidiq_social_post_draft_get` (gratuit). Lis aussi `config.json` (streamers `actif: true`) et la section « Répartition par défaut » de `ROUTINE.md` (étape 1c).

## 4. Diagnostic
Compare chaque clip à la médiane de la chaîne sur la même plateforme. Appuie chaque conclusion sur un chiffre. Grille :
- skip Instagram > 50 % ou % regardé faible = accroche faible (ouvrir pile sur l'action, sous-titre fort dès la 1re seconde) ;
- Reel Instagram à 5 vues ou moins après 24 h, sans alerte de droits d'auteur = Instagram l'a montré à 1 personne qui a zappé : c'est l'accroche des 2 premières secondes qui a échoué, pas le sujet (constat du 17 déc., vérifié dans l'appli). Note le texte d'accroche du clip ;
- **Accroche (suivi depuis le 17 déc.)** : pour chaque clip, lance `python3 scripts/journaux.py` puis lis `journal/accroches.csv` (texte d'accroche, `zoom`, `teaser`, premier mot entendu ; une ligne par clip programmé depuis le 17 déc.). Le teaser est tranché (abandonné le 24 déc. 2026, plus de test) ; pour le zoom, compare le skip IG et le % regardé IG/TikTok des clips zoomés à ceux sans. Dans le rapport, cite le meilleur et le pire texte d'accroche de la veille ;
- beaucoup de vues mais peu d'engagement = fin plate (finir sur la réaction) ;
- bon % regardé mais peu de vues = titre, légende, heure ou hashtags ;
- clip > 35 s avec % regardé faible = trop long ;
- un streamer systématiquement au-dessus ou en dessous = changement de répartition (voir 5b) ;
- une heure systématiquement en dessous = changement d'heure (voir 5e).

## 5. Appliquer (sans demander de validation)
Fais les modifications dans Notion avec `notion-update-page` (`update_content`, plus petite modification possible). Ne touche pas aux autres sections de la page.

### 5a. Règles de sélection, montage et textes (« 📈 Apprentissages »)
- Ligne en italique « Mis à jour le <date> · <n> clips analysés ».
- « Règles actives » (max 10) : une règle dit quoi faire au choix, au montage ou à l'écriture (titre, légende), avec sa preuve chiffrée. Une règle devient active quand **au moins 3 clips** la confirment ; avant, elle va dans « À tester ». Une règle active que 3 nouveaux clips contredisent passe dans « Abandonnées » (avec la raison).
- « À tester » : pistes à essayer sur un clip du jour (Clips du jour en teste une par jour).
- Une règle active ne peut pas contredire les règles fixes (voir plus bas).

### 5b. Répartition des créneaux entre streamers (« 🎯 Répartition des créneaux »)
Sous-section de « 📈 Apprentissages ». Si elle n'existe pas, crée-la à partir de la « Répartition par défaut » de `ROUTINE.md` (étape 1c). Format : un tableau `Streamer | Priorité | Max par jour | Écart min. (jours) | Preuve | Depuis le`.
- **Priorité** : `haute` (passe avant les autres à qualité égale), `normale`, `dernier recours` (seulement si aucun autre streamer n'a un candidat aussi bon), `pause` (aucun clip), `retiré` (sorti de la liste par l'analyse : aucun clip, voir 5f).
- **Max par jour** : 0, 1 ou 2 (jamais plus de 2 pour un même streamer). **Écart min.** : nombre de jours entre deux clips du même streamer (1 = chaque jour possible).
- **Quand changer** : seulement avec au moins **3 clips publiés** de ce streamer analysés, comparés à la médiane de la chaîne sur la même plateforme (ex. « 4/4 Shorts au-dessus de la médiane »). Un seul cran par streamer et par jour (ex. normale → haute, pas normale → pause), pour éviter les va-et-vient. `pause` seulement si au moins 5 clips de ce streamer sont tous sous la médiane sur toutes les plateformes.
- Garde toujours au moins 3 streamers qui ne sont pas en `pause`, `retiré` ni `dernier recours`, pour que les 3 créneaux quotidiens restent remplissables.
- Seuls les streamers `actif: true` de `config.json` figurent dans le tableau.

### 5e. Heures de publication (« 🕐 Heures de publication »)
Sous-section de « 📈 Apprentissages ». Si elle n'existe pas, crée-la à partir de `publication.heures_publication` de `config.json`. Format : un tableau `Créneau | Heure | Preuve | Depuis le` (3 lignes). Clips du jour la lit et la passe à `creneaux.py --heures`.
- **Quand changer** : une heure dont au moins **3 clips** (depuis son dernier changement) sont sous la médiane de la chaîne sur une même plateforme, alors que les autres heures des mêmes jours sont au-dessus.
- **Garde-fous** : toujours exactement 3 heures (3 clips par jour), entre 9:00 et 22:00 (heure de Toronto), au moins 2 h d'écart entre deux heures ; une seule heure changée par jour, de 3 h au plus ; une heure changée n'est plus rechangée avant 3 jours (le temps d'avoir 3 clips).
- Les mêmes heures valent pour les 3 plateformes (pas d'heure propre à une plateforme).
- Une heure changée aujourd'hui vaut dès la prochaine exécution de Clips du jour ; ne déplace jamais un post déjà programmé.

### 5f. Retirer un streamer qui ne marche pas et nettoyer ses posts
Demande de l'utilisateur le 18 déc. : « si après quelques posts le streamer ne fait pas de statistiques, il faut changer et nettoyer les posts sur tous les comptes ».
- **Quand retirer** : au moins **5 posts** de ce streamer analysés (plus de 48 h chacun), et **au plus 1** d'entre eux atteint la médiane de la chaîne sur au moins une plateforme. Tu le fais seul : priorité `retiré` dans « 🎯 Répartition des créneaux » (Clips du jour ne le prend plus), ligne au journal des changements avec la preuve. Pas besoin de passer par `pause` avant. `config.json` ne change pas (c'est Notion qui fait foi).
- **Remplacer** : si moins de 3 streamers restent utilisables (pas `pause`, `retiré` ni `dernier recours`), dis-le dans le rapport et propose 2 ou 3 streamers Twitch qui clippent bien en ce moment (meilleurs clips 24 h de `lister_clips.py` sur des chaînes connues), avec leurs chiffres. Ajouter un streamer reste la décision de l'utilisateur : il a choisi lui-même les streamers sans autorisation de clipping, en connaissant le risque de droits d'auteur.
- **Nettoyer** : liste les posts du streamer retiré qui sont **sous la médiane de leur plateforme** (ceux au-dessus restent : ils rapportent des vues). Comme une suppression YouTube est définitive, pose **une seule** carte de décision (`request_decision`) qui liste ces posts par plateforme (titre, date, vues), avec les options « Supprimer ces posts » et « Garder les posts ». Tant qu'il n'a pas répondu, ne supprime rien. Après le « oui », supprime-les dans le Chrome de l'utilisateur (outils Claude in Chrome, vidIQ ne sait pas supprimer) :
  - TikTok : TikTok Studio `/tiktokstudio/content`, menu « … » du post > Delete (récupérable 30 jours) ;
  - Instagram : le Reel > « … » > Supprimer (récupérable 30 jours dans « Supprimés récemment ») ;
  - YouTube : Studio `/video/<id>/edit` > ⋮ > Supprimer > case à cocher > Supprimer définitivement. L'onglet doit être connecté au compte UnskippedTV, pas au compte Google par défaut. Sinon, demande à l'utilisateur de le connecter et fais le reste en attendant.
  Ensuite, marque chaque ligne « 🗑️ supprimé le <date> (streamer retiré) » dans « 📤 Publications ». Si Chrome n'est pas connecté, dis-le et laisse la liste dans le rapport.
- Un streamer `retiré` n'y revient que si l'utilisateur le demande.

### 5g. Supprimer seul les clips qui ne performent pas
Demande de l'utilisateur le 20 déc. 2026 : « apprends aussi à supprimer les clips qui ne performent pas ». Tu le fais **sans carte de décision**, plateforme par plateforme (un post qui marche ailleurs reste ailleurs).
- **Quand** : seulement un post publié il y a **au moins 7 jours** (les vues d'un post mort n'évoluent plus), pas encore supprimé, et seulement d'après des chiffres lus aujourd'hui (une métrique absente n'est pas un zéro).
- **Seuils** (médiane de la chaîne sur la même plateforme, posts de plus de 24 h) :
  - TikTok : moins de 35 % de la médiane, ou 0 vue, ou marqué « not eligible for the For You feed » (récupérable 30 jours) ;
  - Instagram : 10 vues ou moins (Reel non diffusé ; récupérable 30 jours dans « Supprimés récemment ») ;
  - YouTube : 1 vue ou moins (suppression **définitive** : la médiane YouTube est si basse que seul un Short quasi mort est retiré).
- **Garde-fous** : au plus **3 suppressions par jour** (les plus faibles d'abord, le reste attend le lendemain) ; jamais un post de moins de 7 jours, jamais pour un autre motif que ces seuils.
- **Comment** : dans le Chrome de l'utilisateur (outils Claude in Chrome ; vidIQ ne sait pas supprimer), avec les mêmes chemins qu'en 5f (TikTok Studio `/tiktokstudio/content` > « … » > Delete ; Reel > « … » > Supprimer ; YouTube Studio `/video/<id>/edit` > ⋮ > Supprimer > case > Supprimer définitivement, onglet connecté au compte UnskippedTV, sinon garde le Short pour plus tard et dis-le). Chrome absent : ne demande pas à l'utilisateur d'ouvrir Chrome dans le texte du rapport ; mets ces posts dans la ligne « 🗑️ Suppressions en attente » du rapport (voir 6) et la prochaine analyse où Chrome répond les reprend.
- **Ensuite** : dans « 📤 Publications », remplace le lien du post par « 🗑️ supprimé le <date> (<vues> vues à 7 j) » ; une ligne au journal des changements par suppression ; une ligne par suppression dans le rapport (plateforme, clip, vues contre la médiane).

### 5c. Journal des changements (« 🗒️ Journal des changements »)
Sous-section de « 📈 Apprentissages ». Pour chaque changement appliqué aujourd'hui (règle ajoutée, passée active, abandonnée, répartition ou heure modifiée, streamer retiré, posts supprimés en 5f ou 5g), ajoute en haut une ligne : `<date> · <quoi> · avant → après · preuve`. Garde les 30 dernières lignes. C'est là que Clips du jour voit ce qui est nouveau.

### 5d. Tableau « 📤 Publications »
Mets la colonne Statut des clips analysés à jour (ex. « ✅ 1,2 k vues YT · 800 TT · 300 IG »), en ajoutant les lignes et liens manquants.

## Ce que tu ne changes jamais seul (règles fixes)
Ces points restent des **propositions** à l'utilisateur dans le rapport :
- l'ajout d'un streamer (le retrait se fait seul, voir 5f) ;
- le nombre de clips par jour (exactement 3) ; les heures, elles, se changent seules dans les garde-fous de 5e ;
- l'interdiction des sons sous droits d'auteur (musique reconnaissable) et des thèmes exclus ;
- la modification de posts déjà publiés, et toute suppression hors 5f et 5g (celles de 5f passent par une carte de décision, celles de 5g se font seules dans leurs seuils).

### 5h. Objectif monétisation (« 🎯 Objectif monétisation » dans Notion, sous « 📈 Apprentissages »)
L'utilisateur vise la monétisation (29 déc. 2026 : « n'oublie pas l'objectif de monétisation, et il faut trouver un moyen d'augmenter les vues »).
- **Abonnés** : `stats_cloud.py --youtube --abonnes` donne ceux de TikTok et YouTube ; Instagram : `vidiq_ig_profile` (5 crédits), **le lundi seulement**. Chaque lundi, ajoute une ligne au tableau de suivi (abonnés et vues des 7 derniers jours par plateforme).
- **Voix off** (clips dont le fichier finit par `-voix`, voir `journal/publications.csv` après `journaux.py`) : compare-les aux clips sans voix des mêmes jours (vues, % regardé, skip). Après **5 clips** `-voix` de plus de 48 h : si leur médiane de vues atteint au moins 80 % de celle des clips sans voix sur 2 plateformes sur 3, passe « Clips avec voix par jour » de 1 à 2, puis à 3 après 5 autres clips. Moins de 80 % : garde 1 par jour et change **une** chose (texte d'ouverture, longueur, voix `sur` ou `gel`), note-la dans « À tester ». Deux essais ratés de suite : dis-le dans le rapport, n'augmente pas.
- Pourquoi monter à 2 ou 3 : Instagram juge si **la plupart** des posts des 30 derniers jours sont originaux, et YouTube examine toute la chaîne.
- Une plateforme qui bloque un clip `-voix` ou le marque comme non original : signale-le tout de suite.

## 6. Rapport (dernier message dans ce fil)
Court, en français, dans cet ordre :
1. **Changements appliqués aujourd'hui** : une ligne par changement, `avant → après` et la preuve chiffrée (ex. « Clix : normale → dernier recours (3/3 TikTok sous la médiane : 0, 144, 193 vues contre 212) »). S'il n'y en a aucun : « Aucun changement : <raison> ». Ajoute : « Clips du jour les applique dès 8 h 50. Pour annuler un changement, dis-le ici. »
   Le lundi, ajoute une ligne « 🎯 Monétisation : » (abonnés TikTok / Instagram / YouTube, évolution sur 7 jours, clips avec voix par jour).
2. Tableau clip / plateforme / vues / engagement / % regardé.
3. Ce qui a marché ou non et pourquoi.
4. Propositions qui restent à l'utilisateur (seulement les règles fixes : nouveaux streamers, nombre de clips) et la carte de nettoyage de 5f s'il y en a une : une ligne chacune, sans carte de décision.
5. Problèmes (post TikTok pas public, destination en échec, Notion indisponible, appels refusés).
6. Si des suppressions (5f après le oui, ou 5g) attendent parce que Chrome ne répond pas : une ligne qui commence exactement par « 🗑️ Suppressions en attente (Chrome à ouvrir) : » suivie de chaque post (plateforme, clip, vues). Le chat du projet s'en sert pour envoyer une notification sur le téléphone de l'utilisateur (demande du 21 déc. 2026 : « envoie-moi une notification sur mon tel quand tu veux supprimer »). Essaie aussi l'outil `PushNotification` avec un message court (ex. « 3 posts morts à supprimer : ouvre Chrome sur le PC »). Aucune suppression en attente : pas de ligne, pas de notification.
N'invente aucun chiffre.

Si l'utilisateur répond pour annuler un changement, remets la valeur d'avant dans Notion, ajoute la ligne au journal des changements (« annulé par l'utilisateur ») et confirme en une ligne.
