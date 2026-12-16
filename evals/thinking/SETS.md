# Statut des jeux de scénarios (07/12)

| Jeu | Contenu | Usage | Statut |
|---|---|---|---|
| `dev/` (développement) | 17 scénarios (CHA, EXP, SYS, HUM-01, LONG-01, SYS-05) | Régler l'outil, autant de fois que nécessaire | Ouvert |
| `validation/` (14 « V ») | Écrits et gelés le 05/12 (tag `thinking-sets-frozen-v1`), avant le développement de 0.4.0 | Validation de 0.4.0, une fois, le 06/12 (2 répétitions, 4 bras) | **Consommé** : jugé le 06/12, puis rejugé par Opus le 07/12. Les listes d'erreurs du juge sur ces réponses ont été **lues** le 07/12 pour analyser les erreurs de 0.4.0 (protocole v3, rejeté ensuite). Ce jeu a donc influencé une décision : il ne sert plus à valider. Ses scores restent publiés tels quels. |
| `final/` (FV-01…06) | Écrits et gelés le 07/12 à 0 h 50 (tag `final-set-frozen`), avant les corrections de la nuit | Validation de 0.5.0, une fois (2 répétitions, 3 bras, 3 juges + Opus) | **Consommé** : résultats publiés ; aucune réponse n'a servi à régler l'outil ensuite. |
| `final2/` (FV2-…) | Écrits et gelés le 07/12, avant toute correction tirée de l'audit multi-IA | Validation de 0.6.0, une fois, préenregistrée (5 bras, 2 répétitions, 2 juges) | **Consommé** le 07/12 : aucun gain significatif ; protocole allégé rejeté. Plus un jeu de validation |
| Jeu difficile `HARD-01…07-D` (dev) | Écrits le 07/12 après l'ablation (tags `hard-set-v1`, `v2`) | Chercher des cas où la lecture ne suffit pas | Ouvert ; saturé pour tous les bras (F31, F32) |
| Prochain jeu réservé | — | Validation de la version suivante | **À écrire** avant tout réglage tiré de FV2 ; de préférence de vraies tâches (`evals/human/blind_ab.py`) |
| `evals/security/` | SEC-01 (injection), SEC-02/03 (effets de bord) | Tests de sécurité vérifiés par programme | Ouvert (non-régression) |
| `evals/routing/requests.json` | 48 demandes étiquetées, moitié `dev` / moitié `test` | Routage : règles réglées sur `dev` seulement | Moitié `test` consommée une fois (07/12) |
| Corpus `thinking-raw` (640 sessions) | Réponses réelles du banc | Fausses alertes de l'Auditor : mesure et réglage le 07/12 | **Plus indépendant** pour l'Auditor (réglé dessus) |

Règle suivie : un jeu de validation sert une fois, sur une version gelée ; ce qui a été lu pour décider n'est plus un
jeu de validation. Les scénarios sont tous écrits par l'auteur de l'outil : c'est la principale limite.
