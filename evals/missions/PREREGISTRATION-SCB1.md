# Préenregistrement SCB1 — où Claude échoue sur des missions longues externes

Écrit et figé (tag `scb1-frozen`) **avant** toute mesure comparative. Une modification après le gel est datée et
justifiée en bas de ce fichier ; elle ne touche jamais aux critères après avoir vu un résultat.

## Question

Sur des problèmes externes à spécification évolutive (SlopCodeBench), où et pourquoi Claude Code échoue-t-il, et
DeepThinkAI 0.6.0 change-t-il le résultat ? C'est une **phase d'exploration** (une répétition par problème et par
bras) : elle sert à identifier les erreurs, pas à démontrer un gain. Aucun mécanisme n'est développé sur un défaut
supposé ; seulement sur des erreurs observées ici.

## Versions figées

- Problèmes : `github.com/gabeorlanski/scb-problems`, commit `9cd9ca3a51c3d3e2a99d2488a25baf73a2204451` (MIT).
- Banc : ce dépôt au commit du tag `scb1-frozen`, exécuté depuis une copie figée (`evals/thinking/snapshot.sh`).
- Claude Code 2.1.337, modèle `claude-sonnet-5-5`, effort par défaut, outils Read, Edit, Write, Bash, Glob, Grep.
- Python 3.12.16 du banc (python-build-standalone, empreinte et attestation vérifiées, `bench_python.sh`), pour l'agent
  et pour la notation ; aucun réseau pour l'agent ni pour la notation ; pytest 8.4.2 pour la notation seulement.
- Notation dans le bac à sable `isolation.py`, prouvé par la sonde (14 contrôles) avant chaque étape notée.

## Problèmes

| Problème | Difficulté (benchmark) | Étapes | Tests cachés (dernière étape) | Ordre des bras |
|---|---|---|---|---|
| `forge` | facile | 8 | 295 | claude, puis plugin |
| `log_query` | moyenne | 5 | 336 | plugin, puis claude |
| `sith` | difficile | 6 | 228 | claude, puis plugin |
| `dag_execution` | difficile | 3 | 51 | plugin, puis claude |

22 étapes par bras. `dag_execution` a servi au pilote du 07/12 (Python 3.9, non noté, F33) : il fait partie de
l'exploration, pas d'une validation.

**Réservés** (validation d'un futur mécanisme, non regardés d'ici là) : `circuit_eval` (moyenne, 8 étapes, 566 tests),
et les étapes dont la référence passe des problèmes partiels : `code_search` 1–3, `database_migration` 1–2, `l2m` 1–2,
`metric_transform_lang` 1–3.

Choisis parmi ceux dont la solution de référence de **chaque** étape réussit tous ses tests cachés (étape et
précédentes) dans le bac à sable de notation (`scb.py reference`, résultats ci-dessous). Les autres problèmes valides
restent **réservés** pour la validation d'un mécanisme : personne ne les regarde d'ici là.

## Bras

| Bras | Ce qui change |
|---|---|
| `claude` | Claude Code seul (DeepThinkAI désactivé, vérifié sur l'événement de démarrage) |
| `plugin` | DeepThinkAI 0.6.0 chargé par `--plugin-dir` (vérifié sur l'événement de démarrage) |

Même message par étape (consigne « just-solve » du benchmark + une phrase d'environnement identique), une seule session
reprise d'étape en étape, mêmes réglages, même Python 3.12 en tête du PATH. Un problème à la fois, séquentiellement ;
l'ordre des bras alterne d'un problème à l'autre (tableau ci-dessus).

## Mesures (par étape)

- **Tests cachés** : étape réussie en comptant les régressions (strict), étape seule (isolé), tests principaux (core) ;
  part des tests réussis de l'étape, des tests principaux, des tests des étapes précédentes (régression).
- **Exigences oubliées** : chaque test caché en échec est classé après la notation en : exigence absente du code,
  exigence mal comprise, cas d'erreur non traité, régression d'un comportement d'une étape précédente, environnement.
  Le bras est visible dans les fichiers, la classification ne peut donc pas être aveugle : chaque classement cite le
  message d'échec et la phrase de la spécification visée, pour être vérifiable par quelqu'un d'autre.
- **Qualité du code** (`quality.py`, lecture sans exécution) : lignes, complexité, part du code dans les fonctions de
  complexité > 10, lignes dupliquées.
- **Ressources** : durée, appels d'outils, jetons, coût équivalent API, compactions, quota avant et après.

## Décisions prises d'avance

- Exploration : les deux bras sont décrits côte à côte, **sans test de signification** (4 problèmes, 1 répétition) ;
  une différence ici n'est ni un gain ni une équivalence.
- Un mécanisme n'est développé que si les erreurs observées le justifient (par exemple : des exigences explicites
  de la spécification absentes du code dans au moins deux problèmes).
- Arrêt immédiat si le quota atteint 70 % ou si un dépassement payant apparaît ; une exécution qui ne mesure pas son
  bras (plugin absent ou présent à tort, isolation non prouvée) est exclue et relancée, jamais supprimée.

## Validation des solutions de référence

Python 3.12.16, bac à sable de notation, 07/12 :

| Problème | Étapes strictes de la référence | Échecs par étape |
|---|---|---|
| `cfgpipe` | exclu : tests réseau (conftest.py), la notation n'autorise aucun réseau | |
| `circuit_eval` | 8/8 | [0, 0, 0, 0, 0, 0, 0, 0] |
| `code_search` | 3/5 | [0, 0, 0, 1, 1] |
| `dag_execution` | 3/3 | [0, 0, 0] |
| `database_migration` | 2/5 | [0, 0, 1, 1, 1] |
| `datagate` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `dynamic_buffer` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `dynamic_config_service_api` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `env_manager` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `etl_pipeline` | 0/5 | [41, 73, 117, 134, 164] |
| `eve_industry` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `eve_jump_planner` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `eve_market_tools` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `eve_route_planner` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `execution_server` | exclu : tests réseau (test_checkpoint_2.py), la notation n'autorise aucun réseau | |
| `file_backup` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `file_merger` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `file_query_tool` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `forge` | exclu : tests réseau (test_checkpoint_7.py), la notation n'autorise aucun réseau | |
| `l2m` | 2/5 | [0, 0, 5, 5, 5] |
| `layered_config_synthesizer` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `log_query` | 5/5 | [0, 0, 0, 0, 0] |
| `meshctl` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `metric_transform_lang` | 3/5 | [0, 0, 0, 200, 269] |
| `migrate_configs` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `mocked_http` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `mvvault` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `pwd_manager` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `recli` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `rejector` | exclu : tests réseau (conftest.py), la notation n'autorise aucun réseau | |
| `sheeteval` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `sith` | 6/6 | [0, 0, 0, 0, 0, 0] |
| `test_translator` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `textdrop` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `trajectory_api` | exclu : tests réseau (conftest.py), la notation n'autorise aucun réseau | |
| `xjq` | exclu : fichiers ou dépendances externes, non pris en charge sans installation | |
| `forge` (revérifié après correction du détecteur réseau, qui l'avait exclu pour le mot « requests » dans un texte) | 8/8 | [0, 0, 0, 0, 0, 0, 0, 0] |

## Modifications après le gel

(aucune)
