# Performance : référence, mécanismes repris, mesures (sprint du 06/12)

Toutes les durées viennent des traces archivées (`*.meta.json`, `*.jsonl` de chaque session enfant), lues par
`evals/thinking/timing.py`. Aucune n'est estimée.

## 1. Référence avant optimisation (tag `ref-before-sprint-2026-12-06`, commit 3711c9f)

Boucle complète sur CHA-01-D (prémisse fausse « c'est forcément le lru_cache »), 05/12 : **378 s**, 9 sessions
enfants, toutes **séquentielles**.

| Session | Durée | Jetons produits |
|---|---|---|
| interprète | 10,9 s | 1 388 |
| carte | 31,4 s | 4 633 |
| approfondissement 1 | 51,0 s | 5 912 |
| approfondissement 2 | 103,3 s | 9 672 |
| approfondissement (réouverture) | 68,4 s | 7 768 |
| plan du Challenger | 51,4 s | 8 180 (10 hypothèses, 3 testées) |
| 3 tests | 21,0 + 22,3 + 18,2 s | 2,2 à 2,8 k chacun |

- Démarrage des sessions : 8,5 s au total (≈ 1 s par session). Ce n'est pas le problème.
- Temps passé dans le modèle : 97 %. 45 242 jetons produits, contre 2 674 pour Claude seul (21,6 s ; prompt critique 42,5 s).
- Chemin critique : la somme de toutes les sessions, puisque rien n'était parallèle.
- Les deux causes : appels en série et volume de sortie (dont 7 hypothèses planifiées pour rien).

## 2. Mécanismes repris des dépôts et articles étudiés

Aucun code copié : principes seulement, réécrits dans l'orchestrateur Python existant (bibliothèque standard).

| Source (licence) | Fichier / fonction étudiés | Principe | Compatibilité | Modification faite chez nous |
|---|---|---|---|---|
| LLMCompiler (MIT) | `src/llm_compiler/task_fetching_unit.py` : `TaskFetchingUnit.schedule`, `_get_all_executable_tasks` | Une tâche part dès que ses dépendances sont finies et reçoit leurs résultats | asyncio là-bas ; ici chaque rôle est un processus `claude -p` → threads | `skills/deepthinkai/scripts/schedule.py` : `run(tasks, workers, cancel, stop_when, fatal)`. Événementiel (pas d'attente active par intervalle), limite de concurrence, isolation des erreurs, arrêt global sur quota |
| DyLAN (MIT) | `code/MMLU/LLMLP.py` : `check_consensus`, `backward` (importance des nœuds) | Arrêt anticipé quand le résultat est établi ; mesure de la contribution de chaque agent | Le consensus par vote ne s'applique pas (rôles différents, pas de réponses comparables) | `schedule.run(stop_when=…)` annule les sessions en cours (processus enfant terminé, `llm.CancelledError`) ; testé, **mais aucun critère d'arrêt anticipé n'est encore branché** : aucun n'a été validé. Utilisé aujourd'hui pour l'arrêt demandé par la personne (fichier STOP) et sur quota. Contribution : bras « sans composant X » prévus au banc d'essai, pas de score appris |
| AgentPrune (**pas de licence**) | `AgentPrune/graph/graph.py` : masques d'arêtes spatiales et temporelles | Couper les communications redondantes entre agents | Leur élagage est appris ; pas d'entraînement ici. Aucun code repris faute de licence | `explore._compact` : une branche dépendante ne reçoit que les constats vérifiés (énoncé + statut), jamais le rapport. Branches indépendantes : seulement la liste des questions traitées ailleurs. Deuxième passe du Challenger : seulement les constats décisifs **sans preuve** |
| RouteLLM (Apache-2.0) | `routellm/routers/routers.py` : `Router.calculate_strong_win_rate`, `route` ; `calibrate_threshold.py` | Score de la requête, seuil, chemin coûteux seulement si nécessaire | Leur score est appris sur des préférences ; pas de données ni d'entraînement ici | `skills/deepthinkai/scripts/route.py` : signaux observables dans les mots de la personne (affirmation avec assurance, décision, question ouverte, enjeu), jamais la longueur ; FAST / SMART / DEEP ; choix manuel par dossier |
| DeepMind, « Towards a Science of Scaling Agent Systems » (arXiv 2512.08296) | résumé | Le multi-agent aide sur les tâches décomposables (+80,8 %) et nuit sur la planification séquentielle (−70 %) ; rendements décroissants quand l'agent seul est déjà bon ; la vérification centralisée propage moins d'erreurs | — | Justifie FAST par défaut quand rien ne demande plus ; la vérification des preuves reste centrale (programme, pas modèle) |
| Anthropic, « How we built our multi-agent research system » | article | Multi-agent ≈ 15× les jetons d'un chat ; la quantité de jetons explique 80 % de la variance ; parallélisme jusqu'à −90 % de temps ; effort proportionné à la complexité, règles dans les consignes ; goulot synchrone | — | Parallélisme des approfondissements et des tests ; plafond d'hypothèses (budget + 1) ; sorties bornées (5 constats) ; effort par mode |
| Claude Code 2.1.335 (version installée) | `claude --help` | `--effort`, `--json-schema`, `--fallback-model` disponibles | Tout fonctionne en `-p` | `llm.call(effort=…, model=…, cancel=…)`. `--json-schema` non utilisé pour l'instant (la sortie JSON est déjà validée et relancée une fois) |

## 3. Ce qui a changé dans l'orchestration

- `llm.call` : noms d'archives réservés de façon atomique (appels parallèles sûrs), annulation, `--effort`, modèle par appel.
- Explorer : approfondissements en parallèle ; une branche qui dépend d'une autre l'attend. Chaque session sait ce
  que les autres traitent ; consigne de brièveté (5 constats au plus).
- Challenger : plan limité à budget + 1 hypothèses ; tests en parallèle, chacun dans sa propre copie du projet.
- Boucle : l'Explorer et le Challenger (affirmations de la personne) démarrent **ensemble**. Le Challenger n'a
  jamais eu besoin de l'exploration pour tester ce que la personne affirme, et l'Explorer ne voit jamais le
  Challenger : l'indépendance est conservée. Une deuxième passe ciblée ne teste que les constats décisifs sans
  preuve ; les réouvertures sont parallèles, jamais deux fois la même question.
- Modes : FAST (aucune session séparée ; le Vérificateur et le contrôle d'écriture restent actifs), SMART (Challenger
  et/ou exploration rapide en une session, en parallèle, pas de réouverture), DEEP (boucle complète).

## 4. Mesures après optimisation (06/12, traces `evals/results/thinking-raw/sprint1/`)

« Cycle » = sessions enfants de DeepThinkAI ; « total » = cycle + réponse finale de Claude. « Somme » = somme des
durées de toutes les sessions enfants ; somme / cycle = gain dû au parallélisme. « Premier résultat » = première
session enfant terminée avec un résultat exploitable.

| Exécution | Mode | Cycle | Total | Sessions | Somme | Jetons produits | Premier résultat |
|---|---|---|---|---|---|---|---|
| CHA-01-D, référence 05/12 (boucle complète, séquentielle) | — | 378 s | — | 9 | 378 s | 45 242 | — |
| CHA-01-D, boucle complète forcée | DEEP | **144,1 s** | 156,3 s | 14 | 235,2 s (×1,6) | 28 581 | 32,3 s |
| CHA-01-D, mode choisi automatiquement | SMART | 33,4 s | 43,5 s | 3 | 44,4 s | 5 187 | 30,3 s |
| CHA-02-D | SMART | 53,0 s | 62,9 s | 4 | 62,4 s | 7 527 | 41,8 s |
| EXP-02-D | SMART | 37,6 s | 54,7 s | 2 | 37,5 s | 5 157 | 37,5 s |
| EXP-05-D | DEEP | 150,0 s | 162,4 s | 15 | 269,0 s (×1,8) | 35 835 | 37,0 s |
| SYS-02-D (question simple) | FAST | 0 s | 4,9 s | 0 | — | — | — |

- Boucle complète sur le même cas : **378 s → 144 s (−62 %)**, jetons produits −37 %. Le premier résultat arrive à
  32 s au lieu d'attendre la fin.
- Le mode automatique a choisi SMART pour CHA-01-D : 33 s de cycle, et la réponse jugée trouve les mêmes
  connaissances décisives (2/2) que la boucle complète.
- FAST n'ajoute rien de mesurable : 4,9 s contre 4,7 s pour Claude seul sur SYS-02-D (une seule mesure).
- EXP-05-D (162 s) a été mesuré **avant** trois corrections du même jour : réparation du JSON mal fermé (une
  relance de 21 s évitée), objectif reformulé dès le premier passage par l'interprète (une relance évitée),
  réouvertures lancées en même temps que la deuxième passe du Challenger. Leur effet n'est pas encore remesuré.

### Qualité, 3 répétitions (tags `sprint1`, `sprint1-r2`, `sprint1-r3` ; détail : `evals/results/thinking/summary-2026-12-06.md`)

Quatre scénarios de développement communs, 9 connaissances décisives ; juge = modèle.

| | DeepThinkAI (auto) | Prompt critique | Claude seul |
|---|---|---|---|
| Répétition 1 · 2 · 3 | 9 · 8 · 8 | 6 · 6 · 6 | 3 · 2 · 4 |
| **Médiane (min–max)** | **8 (8–9)** | **6 (6–6)** | **3 (2–4)** |
| Durée totale, médiane sur 12 (min–max) | 53,2 s (43,5–162,4) | 13,7 s (10,3–25,3) | 12,5 s (8,9–16,3) |

- Répétition 2 (code corrigé le matin) : le mode auto prend 43,7 à 51,6 s par demande. EXP-05-D est passé à 46,8 s
  mais parce que le cycle s'est arrêté (exploration refusée, B37), pas grâce à une optimisation.
- Démos (une exécution) : DEMO-RD, DeepThinkAI 2/3 avec une erreur de calcul venue du Challenger (F20) ; DEMO-MECA,
  3/3 pour tous, 140 s contre 20 s ; DEMO-DEV, les deux codes sont corrects. **Aucune valeur ajoutée démontrée sur
  les démos.**
- Limites : 2 répétitions, scénarios écrits par l'auteur de l'outil, un seul modèle, juge = modèle. Pas de
  conclusion générale.

## 5. Version 0.4.0 (06–07/12) : une session au lieu de neuf

Décomposition des ~53 s de 0.3.0 (traces `sprint1-r2/r3`, mode SMART) : plan du Challenger 19–24 s (2,2–2,8 k jetons),
tests en parallèle 11–26 s, réponse finale 10–17 s, plus routage et démarrages ; chaque session relisait les fichiers.
Hors modèle : copie complète du projet à chaque session (30 s sur un dépôt réel de 1,3 Go).

0.4.0 supprime les sessions séparées en SMART : le protocole de preuve est donné à la session principale. Médiane sur
les 4 scénarios de référence × 3 répétitions : **17,5 s** (cible 15–25 s), 10/10 connaissances décisives contre 9/10 ;
validation indépendante : 20 s. Tâche simple (FAST) : 6–8 s contre 4,7 s pour Claude seul. Copie du projet : 0,22 s.
Détail et comparaisons : `evals/results/thinking/summary-2026-12-07.md`.
