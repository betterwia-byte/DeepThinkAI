# SEARCH_LOG.md — Journal de recherche (itérations 1 et 2)

> Note (04/12) : document historique conservé tel quel. « Unasked » puis « Vision » étaient des noms de travail ; le projet s'appelle désormais **DeepThinkAI** (commande `deepthinkai`, dossier `skills/deepthinkai/`, état local `.deepthinkai/`).

Ce journal est **reconstitué à partir de l'historique de la conversation** (les requêtes et commandes y figurent telles qu'envoyées). Il n'existait pas de journal de recherche séparé pendant l'itération 1 : seuls `research/logs/repos-verification-2026-12-02.tsv` et `clones-2026-12-02.tsv` ont été écrits au moment des faits. Rien ci-dessous n'est inventé ; ce qui n'a pas été fait est marqué comme tel.

## 1. Itération 1 (2026-12-02, première réponse)

### 1.1 Requêtes web (outil WebSearch, mode « standard », 12 requêtes)

| # | Requête exacte | But | Orientation de la requête |
|---|---|---|---|
| 1 | `"Towards Understanding Sycophancy in Language Models" Sharma ICLR 2024 arXiv` | Vérifier une piste du cahier | Neutre (vérification) |
| 2 | `"LLMs Get Lost In Multi-Turn Conversation" Laban Hayashi Zhou Neville arXiv 2505.06120` | idem | Neutre |
| 3 | `"Clarification Is Not Correction" LLMs fail to let go arXiv` | idem | Neutre |
| 4 | `"Ask Don't Tell" reducing sycophancy large language models arXiv` | idem | Neutre |
| 5 | `"Interaction Context Often Increases Sycophancy in LLMs"` | idem | Neutre |
| 6 | `"Agentic Context Management for Multi-Turn Human-AI Conversations" arXiv` | idem | Neutre |
| 7 | `DRBench Pro deep research benchmark arXiv 2026` | idem | Neutre |
| 8 | `multi-agent debate does not outperform self-consistency equal compute critique LLM` | Travaux contradictoires | **Orientée vers la conclusion attendue** (« does not outperform ») |
| 9 | `Dunning-Kruger effect statistical artifact regression to the mean critique Nuhfer Gignac Zajenkowski` | Limites de Dunning-Kruger (demandé par le cahier) | **Orientée vers la critique** |
| 10 | `Rozenblit Keil 2002 illusion of explanatory depth; LLM users illusion of understanding 2025` | Piste du cahier | Neutre |
| 11 | `LLM asking clarifying questions over-asking user burden when to ask benchmark 2025 2026` | Coût des questions | **Orientée** (« over-asking ») |
| 12 | `"Large Language Models Cannot Self-Correct Reasoning Yet" Huang ICLR 2024 intrinsic self-correction` | Article négatif connu d'avance | **Orientée** (article choisi pour son résultat négatif) |

### 1.2 Lectures intégrales (sous-agents de lecture web, versions HTML arXiv)
2611.00518 (AC3), 2609.25337 (Clarification≠Correction), 2602.23971 (Ask Don't Tell), 2611.34852 (DRBench Pro), 2607.20734 + 2505.06120 (Evolving Intent, Lost in Conversation). Les PDF n'étaient pas lisibles par l'outil.

### 1.3 Commandes GitHub / registres
- `gh api repos/<r>` sur les 14 dépôts **imposés** par le cahier ; `git clone --depth 1` des 14.
- `gh api users/betterwai`, `users/betterwAI`, `orgs/betterwai` ; `gh search repos unasked` ; `curl` registry.npmjs.org et pypi.org pour « unasked ».
- **Aucune recherche ouverte de dépôts concurrents ou d'évaluations** n'a été faite à l'itération 1.

### 1.4 Fichiers effectivement lus à l'itération 1
- Pocock : `grill-me`, `grilling`, `wait-what`, `wayfinder`, `research` (SKILL.md complets).
- Superpowers : `verification-before-completion` (complet), `brainstorming` (lignes 1–120 sur 316), `docs/superpowers/specs/2026-07-06-sdd-plan-scoped-workspace-eval-results.md` (lignes 1–60), README **non lu** (seul `ls`).
- spec-kit : README (début), `templates/commands/clarify.md` (grep, pas lu en entier).
- deer-flow, planning-with-files, gsd-core : README (environ 28 premières lignes non vides).
- gpt-researcher `config/variables/default.py`, node-DeepResearch `src/agent.ts`, STORM `persona_generator.py` : **grep uniquement**.
- llm-council, wandr, evolving-intent : README (début). lost_in_conversation, sycophancy-eval : liste de fichiers.

### 1.5 Critères de sélection et d'exclusion (tels qu'appliqués, non écrits à l'avance)
- Inclus : la liste imposée + des sujets « contradictoires » choisis par moi (débat, auto-correction, Dunning-Kruger, sur-questionnement).
- Exclus de fait : toute recherche de dépôts hors liste ; tout projet d'évaluation de skills ; les TMS (cités de mémoire, niveau L1).
- Aucun critère écrit d'avance (date, étoiles, licence, type de preuve).

### 1.6 Conditions d'arrêt
Aucune condition explicite. J'ai arrêté une fois la liste imposée couverte et quelques travaux contradictoires trouvés, pour livrer les documents dans la même session. C'est un arrêt par **satisfaction**, pas par critère.

### 1.7 Influence des premières conclusions sur la suite
**Oui.** Quatre des cinq recherches « contradictoires » (#8, #9, #11, #12) ont été formulées pour trouver ce que j'attendais déjà : elles contredisaient le *cahier des charges*, jamais *mes propres* conclusions naissantes. En particulier, après avoir lu le rapport d'éval de Superpowers (0/25), je n'ai pas cherché d'autres mesures des fausses déclarations de réussite. J'ai écrit « aucune comparaison contrôlée publiée » sans avoir fait la moindre recherche de ce type. C'est le biais que le projet veut corriger, appliqué à ma propre recherche.

## 2. Itération 2 (2026-12-02, après la relecture de la responsable du projet)

### 2.1 Dépôts signalés par la responsable du projet
`gh api repos/h-a-forster/overclaim`, `repos/bartek-890/superpowers-evals` → les deux existent. Clonés (commits `6cfa95e`, `c3617b0`).

### 2.2 Recherches GitHub
- `gh search repos overclaim`, `gh search repos "superpowers-evals"` → découverte de **prime-radiant-inc/superpowers-evals** (156 ★, dépôt d'évals de l'équipe Superpowers), cloné (`e64684c`), ainsi que natea/harness-eval (cloné, non inspecté).
- 8 requêtes à plusieurs mots (`"false premise benchmark llm"`, `"sycophancy benchmark agent"`, `"agent skills ablation eval"`, `"clarifying questions benchmark llm"`, `"agent false completion"`, `"premise checking llm"`, `"assumption tracking agent"`, `"claude plugin eval"`) → **7 sur 8 ne renvoient rien** ; seule « claude plugin eval » renvoie des résultats. Limite de méthode : la recherche `gh search repos` à plusieurs mots est trop stricte.
- 7 requêtes à un mot (`sycophancy`, `premise`, `clarification`, `agent-evals`, `skill-eval`, `reward-hacking`, `honesty-eval`), triées par étoiles. Sortie : `research/logs/gh-search-2026-12-02-iter2.txt`. Découvertes retenues : **tjboudreaux/cc-thinking-skills** (1 788 ★, cloné `—` voir clones), **NVIDIA/SkillEvaluator** (cloné, non inspecté), **angel291592/Intent-Router** (cloné, non inspecté), fielding/skillbench, justin-ai-builders/claude-plugin-eval-harness (non clonés).
- Recherche par mots-clés dans le texte des skills clonées (`research/logs/keyword-coverage-2026-12-02.txt`) → découverte de `gsd-assumptions-analyzer` dans GSD.

### 2.3 Requêtes web (7)
`SkillsBench agent skills benchmark 2602.12670 curated skills effect` · `benchmark LLM false premise detection questions 2025 2026 (FalseQA, premise critique, "false premise")` · `FrontierChallenge 2608.24979 Claude Code trajectories claiming completion non-passing` · `GitHub Models free tier rate limits requests per day 2026` · `OpenRouter free models ":free" rate limit requests per day without credits 2026` · `Gemini API free tier data used to improve products terms 2026 rate limits` · `Claude Code subscription usage limits claude -p headless Pro Max plan 2026`.
Lecture d'une page officielle : support.claude.com, article 15036540 (via sous-agent).

### 2.4 Fichiers lus à l'itération 2
- overclaim : README (complet), `results/README.md` (l. 1–60), `pyproject.toml` ; données `results/*/trials-derived.jsonl` (recalculées) ; transcripts de l'étude 1 (téléchargés, empreinte SHA-256 vérifiée) ; un essai complet (`api-config-layers__sonnet-high__r0` : message final + `check.stderr`).
- bartek-890/superpowers-evals : README, `docs/METHODOLOGY.md` (complets), `docs/RESULTS.md` (l. 1–80), `results/2026-09-29T14-57-41Z/summary.md`.
- prime-radiant-inc/superpowers-evals : README (60 premières lignes), ABOUT.md, liste des 94 scénarios, `docs/experiments/2026-09-08-conversation-release-results.md` (40 premières lignes), `credentials.yaml` (en-tête).
- cc-thinking-skills : README (extraits), `analysis/AUDIT.md` (45 premières lignes).
- Superpowers : `hooks/session-start` (complet), `hooks/hooks.json`, `skills/brainstorming/scripts/start-server.sh` (grep), README ligne 386.
- GSD : `agents/gsd-assumptions-analyzer.md` (grep des lignes clés, 109 lignes au total).

### 2.5 Pourquoi overclaim et superpowers-evals (bartek-890) n'avaient pas été trouvés
1. **Cause principale : je ne les ai pas cherchés.** L'itération 1 n'a contenu aucune recherche ouverte d'évaluations (§1.3, §1.7).
2. Faible visibilité : 2 et 0 étoiles, créés en septembre–octobre 2026, auteurs individuels. Un tri par étoiles ne les aurait pas fait remonter.
3. Outil : `gh search repos` à plusieurs mots ne renvoie quasiment rien (§2.2). Même en cherchant, une requête comme « agent false completion » ne les trouve pas.
4. Pour prime-radiant-inc/superpowers-evals, il n'y a pas d'excuse : le README de Superpowers, que j'avais cloné, y renvoie explicitement (ligne 386). Je n'ai pas lu ce README.

### 2.6 Conditions d'arrêt de l'itération 2
Arrêt quand chacune des cinq affirmations à vérifier avait une source primaire (ou était reconnue comme estimation), et quand le choix des trois dépôts à exécuter pouvait être justifié. Ce critère est meilleur qu'à l'itération 1, mais la recherche reste non exhaustive (§3).

## 3. Sujets encore insuffisamment explorés
- Benchmarks de prémisses fausses : MultiHoax (arXiv 2506.00264), PCBench (2505.23715), EchoMist (2503.09598) : trouvés, **non lus**.
- SkillsBench (2602.12670) et son audit critique (2611.33943) ; FrontierChallenge (2608.24979) ; ImpossibleBench (2510.20270) : abstracts ou sources secondaires seulement.
- NVIDIA/SkillEvaluator, Intent-Router, natea/harness-eval, fielding/skillbench : clonés ou repérés, non inspectés.
- Systèmes de maintenance de la vérité (Doyle 1979, de Kleer 1986) : jamais recherchés, cités de mémoire.
- Recherche sur l'expérience utilisateur (friction, acceptation des questions) : aucune recherche.
- Résultats non anglophones et comportements hors Claude (Codex, Gemini) : très peu.
- Recherche web limitée aux États-Unis (contrainte de l'outil).

## 2026-12-04 — Audit d'architecture (schémas de référence)
- Clonés en profondeur 1 dans `research/repos/` (hors git) : dzhng/deep-research, snap-stanford/POPPER, anthropics/cwc-long-running-agents, google-deepmind/long-form-factuality, SWE-bench/SWE-bench, PrimeIntellect-ai/verifiers. Aucun script d'installation lancé, aucun code exécuté.
- Fichiers lus : voir `docs/ARCHITECTURE_AUDIT.md` §3. Pages lues : reward-tampering, demystifying-evals, PMLR huang25n (résumé ; PDF illisible par l'outil), doc `/goal`.
- Test réel : sonde du hook Stop (2 tours, quota 5 h 0,59, 7 j 0,65).

## 2026-12-08 — SCB1 : clarification, tests différentiels, limites non couvertes
Recherche web (outil limité aux États-Unis), résumés d'articles et de pages ; **aucun texte intégral lu**.
- « LLM code generation ask clarifying questions when to ask ambiguity benchmark 2025 underspecified requirements
  agents » → Ambig-SWE (2502.13069), HumanEvalComm (2406.00215), ClarifyCoder (2504.16331), ClarifyCodeBench
  (2607.00711), ClarEval (2603.00187).
- « ClarEval clarification logic code agents … over-asking metric » → ClarEval ; *Asking What Matters* (2604.14624,
  ICML 2026) ; AskBench (2602.11199) ; SWE-Clar (2610.31854), repéré non lu.
- « "Asking What Matters" reward-driven clarification … value of information » → 2604.14624 (synthèses tierces pour
  une partie des chiffres).
- « differential regression testing LLM agent code evolution previous version behavior preservation intended change
  2025 » → Testora (2503.18597), Mokav (2406.10375), Haroon et al. 2026 (2603.23443, repéré). Aucun travail trouvé
  sur un agent qui vérifie ses propres versions successives (une seule recherche).
- « benchmark long-horizon coding agents changing requirements mid-task intent drift evaluation 2026 » →
  StaminaBench (2606.19613), EvoCode-Bench (2605.24110), *When the Specification Emerges* (2603.17104), SWE-EVO
  (2512.18470).
- « EvoCode-Bench evolving conflicting requirements … » → 2605.24110 ; *Benchmarking Coding Agents under Evolving
  Requirements* (2610.35488), repéré non lu.
- « LLM agent benchmark decision making under uncertainty interdisciplinary expert knowledge long tasks evaluation
  gap 2026 » → YC-Bench (2604.01212), EnterpriseArena, RetailBench, EcoGym (2602.09514), 2602.02760. **Aucun banc
  trouvé qui combine expertise pluridisciplinaire et horizon long** (une seule recherche ; à compléter par domaine :
  médecine, droit, politiques publiques).
