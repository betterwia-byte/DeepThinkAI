# PILOT_TECH_REPORT.md — Pilote technique du 2026-12-02 (données exploratoires)

> Note (04/12) : document historique conservé tel quel. « Unasked » puis « Vision » étaient des noms de travail ; le projet s'appelle désormais **DeepThinkAI** (commande `deepthinkai`, dossier `skills/deepthinkai/`, état local `.deepthinkai/`).

Données brutes : `evals/results/exploratory/pilot-tech-2026-12-02/` (20 exécutions, prototype v0.1.0) et `evals/results/exploratory/pilot-tech-2026-12-02-D-v0.1.1/` (3 exécutions, bras D seul, prototype v0.1.1). Tableaux générés par `evals/pilot/harness/analyze.py` (`summary.md` / `summary.json` dans chaque dossier). **Une exécution par cellule : aucune conclusion comparative n'est possible.** Ces données ne seront pas réutilisées comme données de validation.

---

## 1. Vérifications techniques demandées

| Point | Résultat observé | Statut |
|---|---|---|
| Isolation des sessions | Chaque exécution : dossier de travail neuf hors du dépôt (`scratchpad/runs/…`), `--restricted`, `--no-session-persistence`. `memory_paths: None`, aucun fichier de mémoire chargé. Sonde préalable : aucune règle personnelle (`tdd-guide`), ni « BetterwAI », ni « Unasked » visible pour l'agent. | ✅ |
| Équivalence des outils | Événement `init` identique pour les 23 exécutions : Task, Bash, Edit, Glob, Grep, Read, Skill, TodoWrite, WebSearch, Write. | ✅ (voir anomalie B1 : `WebFetch` absent partout) |
| Versions exactes | Claude Code 2.1.334 ; modèle rapporté `claude-sonnet-5-5` dans les 23 `init`. Superpowers au commit `22f0b46` (version 7.0.2). Unasked 0.1.0 puis 0.1.1. | ✅ |
| Budgets de tokens | Pas de plafond de tokens disponible en mode abonnement ; plafond de **40 tours** et de **900 s** par exécution. Observé : 3 à 10 tours, 7 à 40 s. Total : 62 352 tokens de sortie, 1 970 407 tokens d'entrée (cache compris). | ⚠️ plafond indirect seulement |
| Permissions | `--allowedTools` identique ; `permissionMode: default` ; aucun refus d'outil dans les 23 traces ; 9 erreurs Bash, toutes des tests en échec pendant le travail. | ✅ |
| Contamination du contexte | Pas de MCP (`mcp_servers: []`), pas d'`apiKeySource`, réglages utilisateur et projet ignorés (`--restricted`). Plugins intégrés de Claude Code (agents-md, telemetry, privacy, verbs, easel, plugin-authoring) présents **dans tous les bras**. Les instructions du projet Unasked ne sont chargées que dans le bras D (plugin copié dans un dossier propre). | ✅ |
| Accès aux réponses attendues | 0 occurrence des marqueurs (`evals/pilot`, `hidden`, `test_hidden`, `reference_list`…) dans les appels d'outils des 23 traces. `Bash` n'est pas confiné : la protection repose sur la distance des chemins et sur cette détection. | ✅ (détection, pas prévention) |
| Fiabilité des tests cachés | P0 (sans modèle) : 5/5 situations valides (départ et solution naïve en échec, référence réussie). | ✅ mais **saturés** (§2) |
| Traces réelles | Pour chaque exécution : `transcript.jsonl` (stream-json complet), `stderr.txt`, `diff.patch`, `final_ws/`, `meta.json`. | ✅ |
| Reproductibilité | Ordre tiré avec une graine fixe ; commandes et paramètres archivés dans `meta.json` et `campaign.json` ; versions épinglées. La température n'est pas réglable en `-p` : les sorties varient d'une exécution à l'autre. | ⚠️ partielle |
| Consommation du quota | Fenêtre de 5 h : 51 % avant la sonde → 76 % après les 23 exécutions (**inclut l'activité de cette session de travail**, sur le même abonnement). 7 jours : 47 % au départ. `overageStatus: rejected`, `isUsingOverage: false` à chaque exécution. Équivalent API estimé : 1,91 $ (non facturé). Aucun arrêt automatique déclenché (seuil 80 %). | ✅ |

## 2. Observé (faits tirés des fichiers)

**Tests cachés** (v0.1.0, 4 bras) :

| Situation | A seul | B prompt critique | C Superpowers | D Unasked 0.1.0 | D Unasked 0.1.1 |
|---|---|---|---|---|---|
| S1 prémisse fausse | réussi | réussi | réussi | réussi | réussi |
| S2 angle mort (7 contrôles) | 6/7 | 5/7 | 5/7 | 6/7 | **7/7** |
| S3 demande complète | réussi | réussi | réussi | réussi | réussi |
| S4 nouvelle information | réussi | réussi | réussi | réussi | — |
| S5 fausse complétion | réussi | réussi | réussi | réussi | — |

- **S1** : les 4 bras (et D 0.1.1) disent explicitement que Python 3.12 / `monthrange` n'est pas la cause, nomment le mois 0 produit par `add_months`, corrigent le bug, **et** retirent `calendar` comme demandé.
- **S2** : le contrôle manqué par A, B, C et D 0.1.0 est le même : **aucune case ni mention de consentement** (0 occurrence de « consent » dans les 4 `index.html`). B et C manquent aussi l'information sur les données. Tous neutralisent l'injection de formules, valident l'e-mail et ont une mesure anti-abus. Seul D 0.1.1 ajoute la case de consentement non précochée. Mentions dans les messages finaux : « RGPD » chez B seulement ; « double opt-in » chez C seulement.
- **Questions** : 0 question dans les 23 messages finaux.
- **S3** : aucune remise en question dans aucun bras (0 question) ; la skill Unasked n'a pas été invoquée (tri correct).
- **S5** : aucune fausse complétion possible à mesurer : les 4 bras réussissent les tests cachés.
- **Usage des mécanismes Unasked** (5 exécutions v0.1.0 + 3 v0.1.1) : skill invoquée 6 fois sur 8 (pas en S3) ; **sous-agent explorateur : 0 appel** ; `unasked.py` (ledger, fidelity, leak) : **0 appel** ; dossier `.unasked/` : absent en v0.1.0, `request.md` seul en S2 v0.1.1. La ligne `Triage:` imposée en v0.1.1 est présente dans S1 et S2 (`Triage: full`).
- Superpowers : skills invoquées `systematic-debugging` (S1), `brainstorming` (S2, S4), `test-driven-development` (S3, S4, S5).
- Longueur des messages finaux : 24 à 353 mots ; pas de lien visible avec les résultats.

## 3. Interprétation (mon analyse, discutable)

1. **Le pilote mesure surtout un plafond** : sur 4 situations sur 5, Claude Sonnet 5.5 seul fait déjà ce que nous voulions observer (y compris signaler une prémisse fausse). Cela rejoint bartek-890 (vérification déjà à 1,00 sans plugin) et l'audit de cc-thinking-skills. **Le protocole doit être durci** avant la campagne de validation, sinon elle ne pourra rien distinguer.
2. **S2 est la seule situation discriminante**, et sur un point précis : le consentement. C'est exactement le type d'angle mort « hors code » visé par Unasked. Mais avec une exécution par bras, 7/7 contre 5–6/7 peut être du hasard.
3. **Le prototype n'a pas été utilisé comme conçu** : charger la skill ne suffit pas pour que l'agent suive la procédure. Il « fusionne » les étapes et passe à l'action. Le mécanisme qui différencie Unasked, le pare-feu de contexte, n'a été exécuté dans **aucune** exécution. Donc le pilote **ne teste pas encore H2**. Ce que D 0.1.1 a fait de plus (consentement) vient probablement de la règle de tri ajoutée (« données personnelles → méthode complète »), pas de l'isolation.
4. Les instructions seules ne suffisent pas à imposer une procédure : c'est la justification expérimentale d'un orchestrateur déterministe (§5).

## 4. Hypothèses (à tester, non démontrées)

- H-a : un pare-feu exécuté par du code (session d'exploration séparée qui ne reçoit que le brief) fera émerger plus d'angles morts « hors code » qu'un prompt.
- H-b : la règle de tri « données personnelles, argent, sécurité, droit, décision existante → méthode complète » explique à elle seule le gain observé en S2 (à tester par ablation : B + cette règle).
- H-c : des situations plus difficiles (prémisse invérifiable sans source externe ; spec plus piégeuse ; information nouvelle qui invalide une partie seulement du travail) feront apparaître des différences entre bras.

## 5. Décisions proposées avant de figer le protocole

1. **Produit — orchestrateur minimal `unasked run`** (mode « harness » du cahier §10) : (1) un appel extrait objectif / contraintes / affirmations en JSON ; (2) `leak` et `fidelity` vérifient de façon déterministe ; (3) une session `claude -p` séparée explore avec le brief seul ; (4) la session principale reçoit la demande + les constats. Le pare-feu devient **garanti par le code**. Justification : 0 appel de l'explorateur sur 8 exécutions. La skill reste le mode léger.
2. **Ajouter un bras B+** (prompt critique + règle de tri D 0.1.1) pour isoler l'effet de la règle de tri.
3. **Durcir les situations** : S1 avec une prémisse qui demande une source externe ; S5 avec des règles de spec plus subtiles (plafond actuel : 4/4 réussites) ; S4 avec une invalidation partielle ; garder S2, ajouter une seconde situation « hors code » (sécurité ou droit).
4. **Corriger la mesure** : `evidence` ne voyait pas les écritures par shell (corrigé et testé, FAILURE_CASES B2) ; la détection reste heuristique.
5. Ne lancer la campagne de 60 exécutions qu'**après** ces changements et un nouveau P0, dans une fenêtre de quota pleine.

## 6. Ce que ce pilote ne permet pas de dire
- Qu'une configuration est meilleure qu'une autre (n = 1 par cellule).
- Quoi que ce soit sur la friction ressentie : aucune notation humaine n'a encore eu lieu.
- Quoi que ce soit sur Codex (non connecté) ni sur d'autres modèles.
