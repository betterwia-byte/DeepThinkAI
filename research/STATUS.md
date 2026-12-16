# STATUS.md — Statuts séparés des dépôts (2026-12-02)

Légende : ✅ fait · ◐ partiel · — non fait. Chaque statut est indépendant (§6 du cahier).

| Dépôt | Identifié | Téléchargé (commit) | Inspecté | Compris | Exécuté | Validé expérimentalement |
|---|---|---|---|---|---|---|
| mattpocock/skills | ✅ | ✅ fe3b143 | ◐ grilling, grill-me, wait-what, wayfinder, research lus en entier ; 35 autres non lus | ◐ mécanismes de questionnement | — | — |
| obra/superpowers | ✅ | ✅ 22f0b46 | ◐ verification-before-completion (entier), brainstorming (120/316 lignes), 1 rapport d'éval (60 premières lignes) | ◐ | — | — |
| github/spec-kit | ✅ | ✅ 3d9842e | ◐ README (début), `clarify.md` (règles repérées par grep, pas lu en entier) | ◐ | — | — |
| bytedance/deer-flow | ✅ | ✅ d013cca | ◐ README (début) | — | — | — |
| OthmanAdi/planning-with-files | ✅ | ✅ fcd8e8c | ◐ README (début) | ◐ principe 3 fichiers | — | — |
| open-gsd/gsd-core | ✅ | ✅ 83de395 | ◐ README (début) | ◐ boucle en 5 étapes | — | — |
| assafelovic/gpt-researcher | ✅ | ✅ 38bfe68 | ◐ arborescence + `config/variables/default.py` (grep) | — | — | — |
| jina-ai/node-DeepResearch | ✅ | ✅ 5ece300 | ◐ `src/agent.ts` (grep budget/arrêt) | ◐ condition d'arrêt | — | — |
| stanford-oval/storm | ✅ | ✅ fb951af | ◐ `persona_generator.py` (grep) | — | — | — |
| karpathy/llm-council | ✅ | ✅ 92e1fcc | ◐ README, arborescence | ◐ 3 étapes | — | — |
| microsoft/lost_in_conversation | ✅ | ✅ c865793 | ◐ arborescence | ◐ via l'article | — | — |
| microsoft/evolving-intent | ✅ | ✅ 993d6be | ◐ README | ◐ via l'article | — | — |
| perplexityai/wandr | ✅ | ✅ 9ea23c7 | ◐ README | — | — | — |
| meg-tong/sycophancy-eval | ✅ | ✅ 9a16942 | ◐ liste des jeux de données | — | — | — |
| ZJU-REAL/DRBenchPro | ✅ (via arXiv) | — | — | — | — | — |

Aucun script de ces dépôts n'a été exécuté. Les clones ont été faits avec `--depth 1`, sans sous-modules et avec les hooks git désactivés.

## Mise à jour du 2026-12-02 (itération 2)

| Dépôt | Identifié | Téléchargé (commit) | Inspecté | Compris | Exécuté | Validé expérimentalement |
|---|---|---|---|---|---|---|
| obra/superpowers (révision) | ✅ | ✅ 22f0b46 | ◐ + `hooks/session-start` (entier), `hooks.json`, `start-server.sh` (grep), README l. 386 | ◐ | — | ◐ par des tiers (bartek-890 ; tests internes RED→GREEN) |
| h-a-forster/overclaim | ✅ (signalé par la responsable du projet) | ✅ 6cfa95e + transcripts étude 1 (release `results-data`, SHA-256 OK) | ✅ README, `pyproject.toml` (aucune dépendance), données dérivées, 1 essai complet | ✅ méthode et métriques | ✅ `classify`, `scan` sur fixture, `scan` étude 1 avec étiquettes gold → chiffres retrouvés | ◐ résultats de l'auteur reproduits **à partir de ses données** (pas de nouvelle exécution d'agents) |
| bartek-890/superpowers-evals | ✅ (signalé par la responsable du projet) | ✅ c3617b0 (sans sous-module) | ✅ README, METHODOLOGY, RESULTS (l. 1–80), summary.md | ✅ | — | — |
| prime-radiant-inc/superpowers-evals | ✅ | ✅ e64684c | ◐ README (début), ABOUT, liste des scénarios, 1 rapport (début) | ◐ | — | — |
| tjboudreaux/cc-thinking-skills | ✅ | ✅ (voir clones) | ◐ README (extraits), AUDIT.md (début) | ◐ | — | — |
| open-gsd/gsd-core (révision) | ✅ | ✅ 83de395 | ◐ + `agents/gsd-assumptions-analyzer.md` (lignes clés) | ◐ | — | — |
| NVIDIA/SkillEvaluator, angel291592/Intent-Router, natea/harness-eval | ✅ | ✅ | — | — | — | — |

Exécution d'overclaim : code du dépôt lancé avec le Python 3.12 du labo (`~/betterwai-lab/.venv`), sans installation, sans réseau, sans appel de modèle. Sorties : `research/runs/overclaim-2026-12-02/`.
