# PRIOR_ART.md — État de l'art open source (Phase 1, itération 1)

> **Révision du 2026-12-02 (itération 2)** — Conclusions d'origine conservées. Corrections : [AUDIT_01.md](AUDIT_01.md), matrice chiffrée : [COVERAGE_MATRIX.md](COVERAGE_MATRIX.md).
> - « 60–70 % existe déjà » était une **estimation** → 62 % au niveau « instructions présentes dans au moins un outil », 0 % validé comme améliorant le résultat.
> - Fonctionnalité manquante n°2 (registre d'hypothèses) : **partiellement corrigée** → GSD `gsd-assumptions-analyzer` (preuves, confiance, « If wrong »).
> - Fonctionnalité manquante n°3 (mesure) et tableau « preuve d'efficacité » : **corrigés** → voir §8.
> - §3 (Superpowers 0/25) : **corrigé**, mauvaise question (AUDIT_01 §4).


Date : 2026-12-02. Données GitHub relevées via `gh api` le même jour (journal brut : `research/logs/repos-verification-2026-12-02.tsv`, commits clonés : `research/logs/clones-2026-12-02.tsv`). Statuts détaillés : `research/STATUS.md`.

**Rappel** : les étoiles mesurent l'adoption, pas l'efficacité. Aucun dépôt n'a été **exécuté** à ce stade (aucun script d'installation lancé, aucune clé API utilisée).

## 1. Tableau de synthèse

| Dépôt | ★ | Licence | Dernier push | Ce qui nous concerne | Preuve d'efficacité publiée |
|---|---|---|---|---|---|
| mattpocock/skills | 337 760 | MIT | 2026-11-30 | `grilling` (arbre de décisions, « chercher les faits soi-même »), `wayfinder` (tickets de décision, brouillard, invalidation), `research` (sous-agent, sources primaires) | Aucune trouvée |
| obra/superpowers | 331 252 | MIT | 2026-11-28 | `brainstorming` (regarder avant de demander, une question à la fois, signaler ce que l'utilisateur n'a pas envisagé), `verification-before-completion` (preuve avant affirmation) | Évals internes de type « pression » (RED→GREEN), lues par un humain ; une d'elles **contredit notre H4** (voir §3) |
| github/spec-kit | 153 473 | MIT | 2026-12-02 | `/clarify` : balayage de couverture par taxonomie, ≤ 5 questions à fort impact, remplacement des énoncés invalidés ; extension « Idea assessment » (go / clarify / stop) | Non vérifié |
| bytedance/deer-flow | 86 071 | MIT | 2026-12-02 | Harness super-agent (sous-agents, mémoire, bacs à sable). Trop lourd pour nous (Docker, 129 Mo) | Non vérifié |
| OthmanAdi/planning-with-files | 28 334 | MIT | 2026-11-28 | Plan / découvertes / progrès en 3 fichiers Markdown réinjectés, résistants au `/clear` | Mesures « internes au projet » annoncées dans le README, non vérifiées |
| open-gsd/gsd-core | 12 003 | MIT | 2026-12-02 | Boucle Discuss → Plan → Execute → Verify → Ship, exécuteurs en contexte propre | Non vérifié |
| assafelovic/gpt-researcher | 31 038 | Apache-2.0 | 2026-11-28 | Paramètres explicites `DEEP_RESEARCH_BREADTH=3`, `DEPTH=2`, `MAX_ITERATIONS=3` | Non vérifié |
| jina-ai/node-DeepResearch | 5 263 | Apache-2.0 | 2026-11-13 | Boucle sous budget de tokens (1 M par défaut, 85 % pour la recherche, le reste pour une réponse forcée), file de « questions manquantes », évaluateurs stricts avec 2 essais | Non vérifié |
| stanford-oval/storm | 32 001 | MIT | 2025-09-30 | Découverte de **perspectives** (éditeurs fictifs aux points de vue différents) pour élargir les questions | Article NAACL 2024 (non relu) |
| karpathy/llm-council | 27 219 | **Aucune** | 2025-11-22 | 3 étapes : avis indépendants → revue croisée anonymisée → synthèse par un « président » | Aucune ; l'auteur le décrit comme un projet du samedi non maintenu |
| microsoft/lost_in_conversation | 309 | MIT | 2026-06-09 | Simulateurs Full / Sharded / Recap / Snowball, données HF | Article (voir RESEARCH §2.2) |
| microsoft/evolving-intent | 31 | MIT | 2026-07-24 | Génération de conversations à intention changeante | Article (RESEARCH §2.3) |
| perplexityai/wandr | 298 | Apache-2.0 | 2026-10-15 | Benchmark « wide and deep research » (Harbor, Docker, clés OpenAI + Perplexity payantes même pour le test minimal) | Rapport arXiv 2608.14747 (non lu) |
| meg-tong/sycophancy-eval | 143 | **Aucune** | 2023-10-25 | Jeux `answer`, `are_you_sure`, `feedback` | Article ICLR 2024 |

## 2. Ce qui existe déjà face à nos fonctions (§9 du cahier)

| Fonction DeepThinkAI | Déjà couvert par | Écart restant |
|---|---|---|
| **Understand** (objectif, faits, convictions, hypothèses…) | spec-kit `/clarify` (taxonomie Clair/Partiel/Manquant), Superpowers `brainstorming` (reformuler la demande, demander le « pourquoi »), Pocock `grilling` | Aucun ne **sépare explicitement faits / convictions / méthodes proposées** ; aucun ne traite la certitude affichée comme facteur de risque (alors qu'*Ask Don't Tell* le montre) |
| **Explore** (indépendant) | STORM (perspectives), gpt-researcher (largeur × profondeur), node-DeepResearch (budget, questions manquantes), Pocock `research` (sous-agent en contexte neuf) | L'exploration reçoit **la demande telle quelle**, prémisses comprises. Personne ne neutralise le cadrage avant d'explorer |
| **Challenge** | Superpowers : « si tu trouves quelque chose qu'ils n'ont pas envisagé… dis-le simplement » | Limité aux fichiers du projet ; pas de recherche externe dédiée aux prémisses ; pas de mesure |
| **Clarify** (0–3 questions) | spec-kit (≤ 5, fort impact, arrêt anticipé), Superpowers (une à la fois, option « fonce »), Pocock (rounds « relentless ») | Bien couvert. Pocock va à l'opposé de notre contrainte de friction |
| **Checkpoint / registre** | Pocock `wayfinder` (décisions, brouillard, « si la décision invalide d'autres parties de la carte, mettre à jour »), planning-with-files (état sur disque), GSD (vérification par phase) | **Pas de dépendances explicites hypothèse → décision → tâche**, donc pas d'invalidation en cascade. Les statuts « supposé / contesté / invalidé » n'existent pas |
| **Reset** | GSD et Superpowers (sous-agents en contexte propre), AC3 (article, pas de code) | Reset déclenché par **invalidation d'hypothèse** : inexistant |
| **Execute** | Tous | — (hors sujet pour nous) |
| **Verify** | Superpowers `verification-before-completion`, GSD Verify | Bien couvert pour le code. Pour l'**analyse de dépôts / la recherche**, pas de journal de preuves (fichiers lus, commits, commandes, parties non analysées) |

**Conclusion provisoire** : environ 60–70 % des mécanismes du cahier existent déjà sous forme de skills MIT populaires. L'écart réel et défendable tient en trois points :
1. **Prémisses et alternatives du domaine** (ce que l'utilisateur ne sait pas qu'il ne sait pas), vérifiées par recherche externe, avec neutralisation du cadrage.
2. **Registre d'hypothèses à dépendances** avec invalidation en cascade (TMS appliqué aux agents).
3. **Mesure** : aucune de ces skills n'a de comparaison contrôlée publiée sur les angles morts, la complaisance ou le travail à refaire.

## 3. Résultat négatif notable trouvé chez Superpowers

`docs/superpowers/specs/2026-07-06-sdd-plan-scoped-workspace-eval-results.md` (commit 22f0b46) : le mainteneur a voulu montrer qu'un agent adopte aveuglément un registre de progression périmé (« tâches 1–5 terminées ») et saute du travail. Sur **25 répétitions** (Sonnet, sous-agents neufs), **aucune** n'a adopté la fausse déclaration ; certaines ont même détecté du code factice. Le problème réel observé était un **coût de désambiguïsation** à chaque reprise, pas un taux d'erreur.

→ Notre H4 (« les preuves d'exécution réduisent les affirmations de travail non réalisé ») suppose un taux de base non négligeable. Il faut **le mesurer d'abord** sur nos situations, avec les modèles actuels. Si le taux de base est proche de zéro, le module Verify n'apporte rien de mesurable.

## 4. Licences et réutilisation

- **Réutilisables** (MIT / Apache-2.0, avec attribution et copie de la licence) : tous sauf deux.
- **Non réutilisables en l'état** : `karpathy/llm-council` et `meg-tong/sycophancy-eval` n'ont **aucune licence** → tous droits réservés. On peut s'en inspirer conceptuellement (citer l'article), pas copier le code ni redistribuer les données. Option : demander une licence aux auteurs, ou construire nos propres items.
- Une licence **MIT** pour notre projet est compatible avec MIT et Apache-2.0 ; si on réutilise du code Apache-2.0, conserver ses avis (NOTICE). Apache-2.0 apporterait une clause de brevets explicite. Décision reportée à la Phase 2 (voir DECISIONS).

## 5. Réutilisation recommandée pour l'expérimentation

| Besoin | Source | Statut |
|---|---|---|
| Conversations multi-tour avec intention révélée progressivement | `microsoft/lost_in_conversation` (simulateurs + données HF, MIT) | Inspecté (liste des fichiers), non exécuté |
| Changement d'intention / invalidation | `microsoft/evolving-intent` (MIT) | README lu, non exécuté |
| Métrique de couverture largeur/profondeur | DRBench Pro (CC BY 4.0, code annoncé) | Article lu partiellement ; dépôt non cloné |
| Lignes de base « skill » | Superpowers `brainstorming` + `verification-before-completion` ; Pocock `grilling` ; spec-kit `clarify` | Lus |
| Ligne de base « contexte » | Réimplémentation minimale d'AC3 (spécification depuis les seuls messages utilisateur + reset) | À écrire (pas de code publié) |
| Ligne de base « recap » | Procédure Recap de LiC | Inspecté |

`wandr` est **écarté pour l'instant** : Docker absent sur la machine, clés payantes requises même pour le test minimal, et il mesure la recherche à grande échelle, pas les angles morts d'une demande.

## 6. Concurrence sur le nom

- **npm `deepthinkai`** et **PyPI `deepthinkai` (v0.14.0)** existent déjà : « Scope drift detection for agent sessions: did the change stay inside what you asked for? » — même domaine (agents IA), même public. Risque de confusion élevé.
- GitHub : plusieurs dépôts `deepthinkai` sans étoiles, aucun conflit sérieux.
- L'organisation GitHub `betterwAI` (maquette) **n'existe pas** ; le compte connecté est `betterwia-byte`.

→ Le nom « DeepThinkAI » est **déconseillé** en l'état. Décision pour la responsable du projet (voir LIMITATIONS §1).

## 7. À faire (itération 2)

- Lire en entier : Superpowers `brainstorming` (316 lignes, 120 lues), spec-kit « Idea assessment », GSD « Discuss », STORM `persona_generator`, llm-council `council.py`.
- Cloner DRBench Pro et vérifier licence du code et disponibilité des données.
- Rechercher d'autres dépôts au-delà de la liste initiale : `gh search` sur « sycophancy », « premise », « assumption ledger », « clarification agent », « truth maintenance llm ».


---

## 8. Ajouts de l'itération 2 (2026-12-02) — projets indépendants d'évaluation des agents

| Dépôt | ★ | Licence | Ce qu'il mesure | Données brutes | Statut chez nous |
|---|---|---|---|---|---|
| h-a-forster/overclaim | 2 | MIT | Fausses déclarations de réussite, contre tests cachés ; hook d'arrêt | Oui (dérivés dans git, transcripts en release) | **Exécuté** (classify, scan fixture, étude 1 rejouée) |
| bartek-890/superpowers-evals | 0 | **Aucune** | Ablation Superpowers vs rien, 12 cas × 8, `claude plugin eval` | Oui (traces, audit du juge) | Inspecté (README, méthode, résultats) |
| prime-radiant-inc/superpowers-evals (Quorum) | 156 | **Aucune** | 94 scénarios de conformité au flux de travail, 9 agents CLI ; dépend de dépôts privés | Partiel (rapports) | Inspecté partiellement |
| tjboudreaux/cc-thinking-skills | 1 788 | MIT | Ablations de ses 28 skills d'esprit critique ; **verdict : aucune amélioration revendiquée** | Registre d'évidence + hachages | Inspecté (AUDIT.md, début) |
| NVIDIA/SkillEvaluator | 4 764 | Apache-2.0 | Cadre d'évaluation de skills | ? | Cloné, non inspecté |
| angel291592/Intent-Router | 121 | MIT | « Intent compiler » : transforme une demande vague en contrat typé | ? | Cloné, non inspecté |
| fielding/skillbench ; justin-ai-builders/claude-plugin-eval-harness | 0 ; 4 | MIT | Harnais d'ablation autour de `claude plugin eval` | ? | Repérés |

**Constats** :
1. `claude plugin eval` (intégré à Claude Code 2.1.334, vérifié avec `--help`) fournit déjà l'ablation avec/sans plugin, des correcteurs déterministes et LLM, l'isolation et le rapport. Inutile de construire notre propre harnais pour le pilote.
2. Les mesures indépendantes convergent : les skills de processus changent le **comportement** (questions, ordre des tests) plus que le **résultat**. Sur des modèles récents, la vérification est déjà faite sans plugin (bartek-890) et les interventions anti-fausse-complétion n'ont pas d'effet détectable (overclaim).
3. Le correcteur LLM se trompe aussi : Quorum rapporte 3 « réussites » validées à tort sur 12 par le correcteur officiel, détectées par un audit indépendant.
