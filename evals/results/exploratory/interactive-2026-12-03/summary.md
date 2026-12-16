# Comparaison en conversation — 2026-12-03 (exploratoire, 1 conversation par cellule)

Claude Code 2.1.335, claude-sonnet-5-5, `--restricted`, mêmes outils d'exécution. Utilisateur simulé identique : répond seulement si on lui pose une question ; M2 apporte une information qui invalide le recadrage après la première livraison. Données brutes : `*/meta.json`, transcripts (`turn*.jsonl` ou `final_ws/.unasked/calls/`), `runner.log`.

| Scénario | Claude seul (A) | B+ (prompt + règle de tri) | Unasked 0.2 (U) |
|---|---|---|---|
| M1 complexe (7 contrôles) | 7/7 · 1 appel · 32 s · 4 944 tokens sortie | 6/7 (pas de consentement) · 1 · 39 s · 5 964 | 7/7 · 6 appels · 230 s · 28 009 ; explorateur déclenché ; 1 question ; la réponse a modifié le plan |
| M2 invalidation | réussi · 2 tours · 28 s | réussi · 2 · 34 s | réussi · 4 appels · 62 s ; classé « simple » : **ni exploration ni registre** |
| M3 simple | réussi · 1 · 7 s | réussi · 1 · 7 s | réussi · 3 appels · 26 s (dont 1 réécriture inutile, corrigée ensuite) |

Observé : aucun avantage d'Unasked sur les tests cachés ; coût 2 à 7 fois supérieur en temps et en tokens. Ce que seul U a produit : une exploration indépendante visible, une question (double opt-in), des hypothèses explicites, un plan modifié par la réponse. Leur valeur pour l'utilisatrice n'est pas mesurée par ces tests.
Non démontré : réévaluation par invalidation en conditions réelles (M2 a contourné le mécanisme).
