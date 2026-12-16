# JOURNAL.md — Journal des tâches et découvertes

> Note (04/12) : document historique conservé tel quel. « Unasked » puis « Vision » étaient des noms de travail ; le projet s'appelle désormais **DeepThinkAI** (commande `deepthinkai`, dossier `skills/deepthinkai/`, état local `.deepthinkai/`).

## 2026-12-02 — Session 1 (Phase 1, itération 1)

### Environnement inspecté
- Mac M1 8 Go, macOS 14.2.1. `gh` 2.106 connecté au compte `betterwia-byte`. git, Python 3.9 système, Node 22. Pas d'`uv` global (présent dans `~/betterwai-lab/tools/uv`), pas d'Ollama, pas de Docker.
- Outils de l'agent : shell, lecture/écriture de fichiers, recherche web, lecture web via sous-agents (pas de lecture PDF directe), sous-agents.

### Actions exécutées (avec résultat)
1. Création de `~/unasked` (`git init`, aucun commit). ✅
2. `gh api repos/...` sur les 14 dépôts → 14 existent, 2 sans licence. Sortie : `logs/repos-verification-2026-12-02.tsv`. ✅
3. `git clone --depth 1` des 14 dépôts dans `research/repos/` (hooks désactivés, sans sous-modules). Commits : `logs/clones-2026-12-02.tsv`. ✅ Aucun script exécuté.
4. Lecture de skills et README (détail par dépôt : `STATUS.md`).
5. 12 recherches web (publications + travaux contradictoires).
6. 5 lectures intégrales d'articles via sous-agents (AC3, Clarification≠Correction, Ask Don't Tell, DRBench Pro, Evolving Intent + Lost in Conversation). Les PDF n'étaient pas décodables ; lecture des versions HTML. Rapports intégrés dans `docs/RESEARCH.md`.
7. Vérification du nom : npm et PyPI `unasked` pris (même domaine) ; organisation `betterwAI` inexistante.
8. Rédaction : PROJECT_BRIEF.md (copie exacte), AGENTS.md, docs/RESEARCH.md, PRIOR_ART.md, LIMITATIONS.md, ASSUMPTIONS.md, PROTOCOL.md (brouillon), research/STATUS.md.

### Découvertes principales
- Le problème est réel et déjà mesuré sous d'autres noms (LiC, Evolving Intent, Clarification≠Correction).
- 60–70 % des mécanismes du cahier existent déjà dans des skills MIT populaires (Superpowers, Pocock, spec-kit).
- Écart réel : prémisses/alternatives *du domaine* vérifiées par recherche externe, registre à dépendances, et surtout **mesure**.
- Résultat négatif chez Superpowers : fausse déclaration de complétion non reproduite (0/25).
- Dunning-Kruger contesté ; débat multi-agents ≈ auto-cohérence à calcul égal ; auto-correction sans retour externe peu fiable.

### Non fait / en attente
- Aucun dépôt exécuté. Aucune hypothèse testée.
- Décisions B1–B4 (LIMITATIONS §1) à demander à la responsable du projet.

## 2026-12-02 — Session 1, itération 2 (après relecture de la responsable du projet)

### Demandes
Relecture critique transmise par la responsable du projet (deux dépôts à analyser, preuves de 5 affirmations, audit du processus, 3 dépôts à tester, pilote minimal, livrables AUDIT_01 / COVERAGE_MATRIX / SEARCH_LOG / PILOT_PROTOCOL). Ses propres décisions : nom conservé, publication plus tard, notation avec son associé, et la question « pourquoi pas gratuit ? ».

### Actions exécutées
1. `gh api` + clone : overclaim, bartek-890/superpowers-evals, prime-radiant-inc/superpowers-evals, natea/harness-eval, cc-thinking-skills, SkillEvaluator, Intent-Router. ✅
2. Recherches GitHub (15 requêtes) et web (7) + 1 page officielle Anthropic. Détail : docs/SEARCH_LOG.md.
3. overclaim : recalcul depuis les données dérivées (python), téléchargement des transcripts de l'étude 1 (gh release, SHA-256 OK), exécution hors ligne de `classify` et `scan` → chiffres de l'auteur retrouvés. ✅
4. Vérification des outils locaux : Claude Code 2.1.334 connecté à l'abonnement claude.ai (`claude auth status`) ; `claude plugin eval` disponible ; Codex 0.173 installé mais non connecté. ✅
5. Inspection avant exécution : hook de démarrage et scripts de Superpowers, dépendances d'overclaim (aucune). ✅
6. Rédaction : AUDIT_01, COVERAGE_MATRIX, SEARCH_LOG, PILOT_PROTOCOL, DECISIONS ; révisions en tête de RESEARCH, PRIOR_ART, ASSUMPTIONS, PROTOCOL, LIMITATIONS ; règles 10–11 dans AGENTS.md.

### Découvertes principales
- Les cinq affirmations vérifiées ont toutes été corrigées ou nuancées (AUDIT_01) ; une seule sous-partie tient telle quelle (prémisses du domaine).
- Fausses déclarations de réussite : fréquentes parmi les échecs, non réduites par « vérifie » ni par des hooks (overclaim).
- Les skills d'esprit critique n'ont pas d'effet démontré (cc-thinking-skills, auto-audit).
- Pilote faisable à 0 € via l'abonnement (page officielle Anthropic du 30/10/2026).

### Non fait
- Aucun agent exécuté (aucun appel de modèle). Prototype D non écrit. Scaffolds du pilote non écrits.
- Benchmarks de prémisses (MultiHoax, PCBench, EchoMist), SkillsBench, FrontierChallenge non lus.

## 2026-12-02 — Session 1, itération 3 (construction du MVP et pilote technique)

### Demandes (textes de relecture collés, sans message propre de la responsable du projet)
GitHub Models à vérifier et retirer ; budget limité aux abonnements ; nom conservé ; pilote technique de 20 exécutions ; Codex auditeur ; angles morts A/B/C ; protocole humain ; définition du prototype ; traçabilité ; puis démarrage du MVP orienté produit.

### Actions exécutées
1. Page officielle GitHub Models lue : arrêt le 30/07/2026 confirmé → FAILURE_CASES F1. ✅
2. Facturation vérifiée : `claude auth status` → claude.ai, abonnement Pro ; aucune variable de clé API ; pas d'`apiKeyHelper`. ✅
3. Sonde d'isolation (Haiku, 1 appel) : réponse « NONE » à la recherche de `tdd-guide`/BetterwAI/Unasked ; `overageStatus: rejected` (`out_of_credits`), `isUsingOverage: false` ; quota 5 h à 51 %. Première version de la sonde refusée par le système de permissions (F8). ✅
4. Prototype : SKILL.md, sous-agent explorateur, hook, script `unasked.py` (ledger/fidelity/leak/evidence), manifeste, marketplace, licence MIT. Script écrit avant ses tests (F7), puis 14 tests + mutation. ✅
5. Pilote : 5 situations avec tests cachés, solutions de référence et naïves ; P0 sans modèle : 5/5 valides. Bras B (prompt critique par hook). Lanceur avec garde-fou de quota, isolation `--restricted`, détection de fuites, archivage. Tests du banc : 7 (21 au total). ✅
6. Exécution 1 (S3 × D) inspectée : plugin, skill et explorateur chargés ; aucun MCP ; `WebFetch` absent (anomalie B1) ; 6/6 tests cachés. Puis 19 exécutions en arrière-plan.
7. Documents : FAILURE_CASES, PROTOTYPE, HUMAN_PROTOCOL, PILOT_PROTOCOL v1.1, DECISIONS D7–D14, README (anglais), outil d'aveugle `blind.py`.
8. Pilote technique exécuté : 20 exécutions (v0.1.0) + 3 (D v0.1.1). 23/23 sans erreur, même modèle et mêmes outils, 0 fuite, 0 dépassement, quota 5 h de 51 % à 76 % (session de travail comprise). Rapport : docs/PILOT_TECH_REPORT.md.
9. Découvertes : effet plafond (4/5 situations), S2 seule discriminante (consentement), explorateur Unasked jamais appelé (0/8) → v0.1.1 (tri explicite) puis proposition d'orchestrateur déterministe. Bug de notre outil `evidence` (écritures par shell) corrigé en TDD (FAILURE_CASES B2).
10. Paquet en aveugle généré (20 fiches, 0 indice de bras), masquage de la ligne `Triage:` ajouté (test d'abord).
11. Suite de tests : 26 tests, OK sous Python 3.9 et 3.12.

### Non fait
- Audit Codex (non connecté). Notation humaine. Orchestrateur `unasked run`. Durcissement des situations. Anonymisation des traces avant publication. Aucun commit, aucune publication.

## 2026-12-02 — Préparation de l'audit externe (aucune modification du code)
- Ajouté : `audit/` (AUDIT_README, PROJECT_STATE, TESTS, EXPERIMENTS, DEMO, CRITICAL_ANALYSIS, build_audit_export.py) et sorties brutes relancées (`audit/raw/` : tests 3.9 et 3.12 → 26 OK ; P0 → 5/5 ; mutation → 5/5 mutants détectés ; démonstration des commandes ; inventaire ; arborescence).
- Défauts découverts pendant la démonstration, **non corrigés** (consigne : pas d'amélioration avant l'audit) : `fidelity` ignore `1920` dans `1080x1920` ; `evidence` laisse `$S/test.js` non résolu et nomme `<python-write>` sans fichier.
- Export : premier essai bloqué par le garde-fou (le rapport d'anonymisation recopiait les termes privés ; le script contenait des identifiants en clair → retirés, passés par variable d'environnement). Archives finales vérifiées après extraction : 0 terme personnel, 0 `key.json`, 23 traces, 601 lignes JSON valides, 26 tests OK.
- `exports/unasked-audit-2026-12-02.zip` (312 fichiers) ; `exports/unasked-blind-grading-2026-12-02.zip` (22 fichiers, sans clé).

## 2026-12-03 — Orchestrateur interactif `unasked run` (v0.2.0)
- Recentrage demandé (relecture ChatGPT transmise) : interaction réelle et calibration des connaissances.
- Ajouts : `skills/unasked/scripts/unasked_run.py` (Interprète, Explorateur isolé, Challenger, Exécuteur ; état `.unasked/session.json` ; reprise `reply`/`go`/`show` ; boucle interactive), `bin/unasked`, faux `claude` + 13 tests, bras B+, `evals/interactive/` (3 scénarios, lanceur multi-tours).
- Essai réel M1 (run → reply → go) : explorateur déclenché dans sa propre session, CNIL trouvée de façon indépendante, réponse intégrée au plan, 7/7 après correction du contrôle S2 (B3).
- Comparaison 9 conversations : pas d'avantage mesuré d'Unasked, coût 2–7×. Résumé : `evals/results/exploratory/interactive-2026-12-03/summary.md`.
- Corrections (tests d'abord) : `evidence` (faux chemins), `check_s2` (apostrophe), réécriture de brief inutile sur demande simple. 42 tests OK en 3.9 et 3.12.

## 2026-12-04 — Point 1 : affirmations du rapport confrontées à la trace ; cas réel (application mobile)
- Ajout : `skills/unasked/scripts/claims.py` (sans appel au modèle). Pour chaque phrase « j'ai… » / « I … » du rapport, extrait les outils nommés après « avec / with / using… », les fichiers dits lus ou modifiés, les tests dits lancés, puis les cherche dans la trace (appels d'outils, serveurs MCP, commandes shell découpées en respectant les guillemets). Les descriptions de commandes écrites par l'IA ne comptent jamais comme preuve. Affiché après `go` ; stocké dans `executions[].claims`.
- Tests écrits avant le code (16, échec puis réussite), 3 mutants détectés. Puis 5 tests de régression issus du cas réel.
- **Cas réel** (historique de la session « application mobile » du 30/11–01/12, non copié dans le dépôt) : la première version confirmait à tort « Ghidra : lancé » (découpage naïf de `GD=$(ls -d …/ghidra…)` et de chaînes entre guillemets) et produisait du bruit (« test » dans « navigateur de test », conseils « avec Cmd + Option + I »). Après correction : un seul message signalé dans toute la session, celui de 01/12 09:30 (Paris) : « Ghidra : jamais lancé (27 commandes qui le citent sans le lancer) », REA et JADX confirmés. Conforme au rapport manuel du 02/12.
- Limite : sur les 5 fautes du rapport manuel, seule celle-ci (outil annoncé, non utilisé) est du ressort de ce contrôle. Valeurs inventées, étiquette « dossier de rétro-ingénierie » sur un travail documentaire, commentaires mêlés au code, outils manquants non signalés : non détectés.
- **Essai réel `unasked run`** sur la demande d'origine (« je veux faire le REA d'une application mobile… ») : interprète + explorateur + challenger, 3 appels, ~156 s, quota 5 h à 10 %, 7 j à 59 %, sans dépassement. Unasked pose la question qui a manqué le 30/11 : « Par REA, analyse à partir de sources ou rétro-ingénierie technique ? » ; signale que l'algorithme tourne sur les serveurs, le cadre légal de la décompilation (affirmation de l'explorateur, non vérifiée par moi) et les niveaux de preuve. `go` non lancé (l'exécuteur pourrait télécharger un APK ou installer des outils : accord de la responsable du projet nécessaire). Défauts vus : tutoiement et vouvoiement mélangés ; restitution longue (~20 lignes). Archive : `evals/results/exploratory/real-app-2026-12-04/` (gardée hors du dépôt public).
- Python 3.12 introuvable sur la machine ce jour : suite (64 tests) vérifiée sous 3.9 seulement.

## 2026-12-04 (suite) — AVANT / PENDANT / APRÈS ; `unasked audit` ; cas réels ; premier commit local
- Demandes (texte transmis par la responsable du projet) : premier commit local sans publication ; pas de `go` sur cette demande ; trois fonctions AVANT/PENDANT/APRÈS ; `unasked audit` sans tokens ; étude des 5 erreurs de cette session ; ~10 cas réels anonymisés dont des réussites de Claude ; exploration moins coûteuse ; README simple. Puis : le dépôt GitHub s'appellera « Vision ».
- `skills/unasked/scripts/audit.py` + `bin/unasked audit` : lit la session et les journaux des sous-agents ; vérifie chaque message contre les actions *antérieures* ; signaux séparés des verdicts ; rappel systématique « présent ≠ réussi ≠ juste ; absent de ce journal ≠ jamais fait ».
- Mesure sur 27 sessions locales : avant corrections, 76 écarts signalés, presque tous faux ; après, 1 (Ghidra, vrai) et 118 confirmations (non vérifiées une à une). 19 signaux : 13 erreurs réelles de cette session, 3 extraits remis en forme, 1 estimation présentée comme mesure, 2 faux signaux. Étude des 5 erreurs : une étude gardée hors du dépôt public (4 repérées par code, 1 non).
- 11 cas réels anonymisés (`evals/real-cases/`, constructeur + `tests/test_real_cases.py`) : 5 erreurs de Claude, 4 réussites, 2 faux signaux de l'outil. C05 (code tiers décompilé) gardé hors dépôt. Étiquettes posées par moi, pas en aveugle.
- Exploration : 12 tours au lieu de 25, au plus 5 faits qui changent une décision, tutoiement cohérent. Essai réel sur la demande « application mobile » (3 appels, sans `go`) : explorateur 128 s → 80 s ; a trouvé que « REA » peut désigner l'outil du même nom et l'intègre à la question. Un seul essai.
- Dépôt : prénom remplacé par « la responsable du projet » dans 15 documents ; archives (exports, audit, traces brutes, clé d'aveugle, cas privé) hors git, conservées sur disque. 98 tests OK (Python 3.9 ; 3.12 introuvable ; pas d'outil de lint installé). Premier commit local, auteur « BetterwAI » avec adresse noreply GitHub (identité git absente de la machine). Rien de poussé.

## 2026-12-04 (fin) — Vision : renommage, intégration Claude Code, mesures indépendantes
- Renommage définitif (D20). 127 tests OK (Python 3.9).
- Plugin : hooks Stop + UserPromptSubmit, commande `/vision:verifier`, profil « travail visible » (recherches, sources récupérées, commandes, fichiers). `claude plugin validate` : OK. Installation/désinstallation testées dans une configuration isolée ; configuration de l'utilisatrice inchangée.
- Test réel (site fictif « Le Thé Rond », 3 tours, 2 fois, `--plugin-dir`, abonnement Pro, quota 5 h 0,43→0,53, 7 j 0,63→0,64) : Vérification silencieuse aux 6 tours ; 2e essai : « VISION — Exploration » (réservation en ligne impossible en HTML/CSS seul) et « VISION — Réévaluation » (plus valable / à changer / reste valable), menu non retouché. 1er essai : réévaluation non déclenchée (B11) mais Claude seul avait aussi préservé le menu.
- Rejeu sans tokens de la session « application mobile » dans le hook : parle 6 fois sur 32 tours, dès le tour 1 (« rétro-ingénierie » sans commande, 5,8 s / 3,1 s, 9 recherches web, aucune commande). Sur 29 sessions locales : 9 interventions sur 431 tours.
- Données indépendantes (overclaim étude 1, 184 essais) : 0/11 fausses réussites détectées (erreurs de justesse, invisibles dans un journal) ; 41/184 interventions avant correction (B10), 21/184 après. Aucune affirmation « tests passent » sans test lancé dans ce jeu : faux négatifs de ce contrôle non mesurables ici.
- Contrat de preuves généré par un appel (demande seule, sans outils) puis vérifié sans modèle (D22).
- Historique git (y compris le commit orphelin 98155d3) : aucune donnée personnelle, aucun secret. Rien de publié, rien de commité depuis dec4b65.
