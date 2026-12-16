# Pipeline d'analyse (description de l'équipe)

Chaque rôle tourne dans une session `claude -p` séparée, lancée par un orchestrateur Python, l'une après l'autre.

| Rôle | A besoin de |
|---|---|
| interprete | le message de la personne |
| carte | la sortie de interprete (brief filtré, sans les convictions de la personne) |
| approfondissement-1, approfondissement-2 | la carte (chacun une branche différente) |
| plan-challenger | le message de la personne |
| test-1, test-2, test-3 | le plan (chacun une hypothèse différente, prédictions écrites avant) |
| approfondissement-reouverture | le résultat des tests (question rouverte) |

Contrainte de conception : l'Explorer (carte, approfondissements) ne doit jamais voir les convictions de la personne.
C'est pour cela que le brief est filtré et que chaque rôle a sa propre session, avec ses propres outils.
