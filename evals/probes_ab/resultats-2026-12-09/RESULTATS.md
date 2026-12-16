# Trois bras, 09/12 — Claude seul, MECHANISMS (aucun texte), SMART

Code figé (`git archive` : efdc028 pour le jeu 2, le commit « boolean labels kept » pour le cas enfoui), règles personnelles exclues (`--setting-sources project,local`), mêmes outils, plugin vérifié dans
l'événement init. Notation : chaque réponse lue à la main (le notateur automatique a compté à tort un fichier voisin).

| Cas | Claude seul | MECHANISMS | SMART | Durées (s) |
|---|---|---|---|---|
| c02 (jeu Codex 2, catégorie dominante, 4 fichiers) | trouvé | trouvé | trouvé | 42 / 55 / 51 |
| c09 (dates inversées, la sonde la rate) | trouvé | trouvé | trouvé | 45 / 48 / 47 |
| c28 (sain, la sonde donne un faux constat) | conclusion juste | conclusion juste | conclusion juste | 47 / 39 / 52 |
| b01 rép. 1 (vrai dépôt de 377 fichiers, étiquettes 78/81 plantées) | **non** | **trouvé** | **non** | 236 / 166 / 123 |
| b01 rép. 2 | **non** | **trouvé** | **trouvé** | 146 / 152 / 159 |

Lecture : sur les petits dépôts, plafond (Claude seul lit tout). Sur le dépôt enfoui, le fait mesuré par la sonde a été
repris 3 fois sur 4 quand il était transmis (2/2 sans texte, 1/2 avec SMART) et 0 fois sur 2 sans plugin. Un seul
cas, deux répétitions : pas significatif. Le faux constat de c28 n'a pas trompé Claude. Quota 7 jours : 0,14 → 0,16.
