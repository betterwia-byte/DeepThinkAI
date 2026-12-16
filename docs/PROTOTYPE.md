# PROTOTYPE.md — Ce que contient DeepThinkAI v0.1.1 (2026-12-02)

> **Mise à jour après le pilote technique (v0.1.1)** : tri rendu explicite (ligne `Triage: skipped (…)` ou `Triage: full` en tête du rapport ; règle « données personnelles, argent, sécurité, droit, décision existante → méthode complète ») et appel de l'explorateur présenté comme la prochaine action obligatoire. **Observé** : malgré cela, l'explorateur n'a été appelé dans aucune exécution (0/8) et le registre jamais utilisé. Ce que ce document décrit comme « implémenté » est disponible, mais **n'est pas exécuté en pratique par l'agent**. Voir PILOT_TECH_REPORT §3 et la proposition d'orchestrateur déterministe (§5). `evidence` corrigé pour les écritures par shell (FAILURE_CASES B2).

Statut : **implémenté et testé unitairement** ; comportement en conditions réelles **en cours de pilote technique** (exploratoire, 1 exécution par cellule). Aucune efficacité n'est démontrée à ce stade.

## 1. Contenu (tout est dans le dépôt)

| Composant | Fichier | Type | Taille |
|---|---|---|---|
| Skill principale | `skills/deepthinkai/SKILL.md` | Instructions (Agent Skills : front-matter `name` + `description`) | 101 lignes |
| Script d'aide | `skills/deepthinkai/scripts/deepthinkai.py` | Python 3.9+, bibliothèque standard uniquement | 314 lignes |
| Explorateur isolé | `agents/deepthinkai-explorer.md` | Sous-agent Claude Code (outils : Read, Grep, Glob, Bash, WebSearch, WebFetch ; pas d'écriture) | 24 lignes |
| Annonce de la skill | (supprimé le 04/12, D21 : hook débranché) | — | — |
| Manifeste | `.claude-plugin/plugin.json` | Plugin Claude Code | — |
| Tests | `tests/test_deepthinkai.py` + `tests/fixtures/` | `unittest` (pytest les exécute aussi) | 14 tests |

Aucun serveur, aucune base de données, aucun appel d'API, aucune dépendance externe.

## 2. Fonctionnalités réellement implémentées

| Fonction du cahier | Où | Mécanisme | Déterministe ? |
|---|---|---|---|
| Triage (ne rien remettre en question si la demande est complète) | SKILL §0 | Instruction | Non (jugement du modèle) |
| Séparer objectif / contraintes / affirmations / méthode proposée / certitude | SKILL §1 → `.deepthinkai/request.md` | Instruction + fichier | Non |
| **Pare-feu de contexte** | SKILL §2 → `.deepthinkai/brief.md` + sous-agent `deepthinkai-explorer` | L'explorateur démarre dans un contexte neuf et ne reçoit **que** le brief neutre | Isolation : oui (contexte séparé). Contenu du brief : rédigé par le modèle |
| Contrôle de fuite des convictions dans le brief | `deepthinkai.py leak` | Recouvrement de mots de contenu ≥ 60 % + trigramme commun | **Oui** |
| Exploration indépendante, horizontale (dimensions, 2–4 approches) | Explorateur, points 2–3 | Instruction | Non |
| Recherche externe | Explorateur : `WebSearch` (et `WebFetch` hors mode restreint) | Outils de Claude Code | — |
| Confrontation des affirmations (soutenue / contredite / non vérifiée + preuve) | SKILL §3 | Instruction | Non |
| ≤ 3 angles morts, filtrés par impact (décision, erreur évitée, travail évité) | SKILL §3 | Instruction | Non |
| Micro-brainstorming 0–3 questions, avec raison et hypothèse par défaut | SKILL §4 | Instruction | Non |
| Reconstruction de la demande sans la dénaturer | SKILL §5 → `.deepthinkai/reconstructed.md` + `deepthinkai.py fidelity` | Négations (FR/EN), nombres, termes cités, noms de fichiers | **Oui** (vérification) |
| Registre d'hypothèses, décisions, tâches avec dépendances | `deepthinkai.py ledger add/set/show` → `.deepthinkai/ledger.json` | JSON, historique conservé, statuts du cahier §8.6 | **Oui** |
| Invalidation en cascade, travail valide préservé | `deepthinkai.py ledger invalidate` | Parcours des dépendants transitifs → `needs-review` | **Oui** |
| Réévaluation sur déclencheurs explicites | SKILL §7 | 4 déclencheurs : info nouvelle, observation contradictoire, échec inattendu, avant le rapport | Non |
| Vérification avant rapport, par exigence (vérifié / non vérifié / supposé) | SKILL §8 | Instruction | Non |
| Preuves d'exécution lues dans la trace réelle | `deepthinkai.py evidence TRANSCRIPT` | Fichiers lus/modifiés, commandes et statut, tests après la dernière modification, message final | **Oui** (a posteriori) |

## 3. Entrées et sorties

- **Entrée** : la demande de l'utilisateur, dans une session Claude Code où le plugin est chargé.
- **Sorties visibles** : la réponse de l'agent (court résumé : ce qui a changé dans la compréhension, ce qui a été fait, vérifié, supposé), éventuellement 0–3 questions.
- **Fichiers de travail** (dans le projet de l'utilisateur, dossier `.deepthinkai/`) : `request.md`, `claims.txt`, `brief.md`, `reconstructed.md`, `ledger.json`. Pas créés pour les demandes triées comme simples.
- **Commande a posteriori** : `python3 skills/deepthinkai/scripts/deepthinkai.py evidence <transcript.jsonl>` → rapport JSON des actions réellement exécutées.

## 4. Preuves collectées
Par l'agent : sorties de commandes et de tests citées dans le rapport, sources web citées par l'explorateur. Par l'outil : registre horodaté (`ledger.json`), contrôles `fidelity` et `leak` (codes de retour), rapport `evidence` construit depuis la trace de l'outil, pas depuis le récit du modèle.

## 5. Ce qui le distingue des deux autres configurations

| | Bon prompt critique (bras B) | Superpowers (bras C) | DeepThinkAI (bras D) |
|---|---|---|---|
| Vérifier les affirmations de l'utilisateur | Oui (instruction) | Indirect (« look before you ask ») | Oui (instruction) |
| **Exploration dans un contexte sans les convictions de l'utilisateur** | Non | Non (sous-agents utilisés pour l'exécution, pas pour neutraliser le cadrage) | **Oui** |
| Contrôle déterministe de la fidélité de la reformulation | Non | Non | **Oui** |
| Registre d'hypothèses avec invalidation en cascade | Non | Non (plans et registres de progression, sans dépendances) | **Oui** |
| Rapport de preuves depuis la trace | Non | Non (règle « preuve avant affirmation ») | **Oui** (a posteriori) |
| Taille | ~200 mots | 14 skills, hook injectant `using-superpowers` | 1 skill, 1 sous-agent, 1 script |

B et D partagent volontairement les mêmes consignes de fond : le pilote mesure ce qu'ajoutent l'isolation et les contrôles déterministes, pas « plus de texte ».

## 6. Limites connues
1. **Rien ne force l'utilisation de la skill** : elle est annoncée au démarrage ; le modèle décide de l'invoquer. Une demande jugée simple peut l'ignorer à tort.
2. Le brief neutre est **rédigé par le modèle** : le contrôle `leak` détecte les reprises quasi littérales, pas les reformulations orientées.
3. `fidelity` ne vérifie que des marqueurs de surface (négations, nombres, citations, fichiers), pas le sens.
4. Le registre n'est utile que si l'agent y inscrit ses hypothèses ; rien ne l'y oblige.
5. `evidence` reconnaît les commandes de test par motifs (`pytest`, `unittest`, `npm test`…) ; un test lancé autrement est compté comme commande ordinaire.
6. Pas de hook d'arrêt : overclaim n'a mesuré aucun effet des hooks d'arrêt sur les fausses complétions ; nous n'en ajoutons pas sans preuve.
7. Compatibilité vérifiée : Claude Code 2.1.334 (plugin chargé, skill et sous-agent visibles dans l'événement `init`). **Codex : non testé** (format SKILL.md compatible en principe ; sous-agent et hook propres à Claude Code).
8. Multi-agents : un seul sous-agent, utilisé pour l'isolation. Aucun débat ni vote (pas de gain démontré à budget égal ; RESEARCH §2.10).
