# AUDIT_01.md — Vérification des affirmations de l'itération 1

Date : 2026-12-02. Déclencheur : relecture critique transmise par la responsable du projet. Méthode : pour chaque affirmation, j'indique la formulation exacte d'origine, la source, le passage, les données disponibles, ce que j'ai moi-même vérifié et le verdict. Les anciennes conclusions sont **conservées** dans RESEARCH.md / PRIOR_ART.md avec un renvoi vers cet audit.

Verdicts : **Maintenue** · **Nuancée** · **Corrigée** (fausse ou trop forte) · **Estimation** (pas de preuve, jugement personnel).

---

## Affirmation 1 — « 60 à 70 % du cahier des charges existe déjà »

- **Formulation d'origine** : PRIOR_ART.md l. 39 : « environ 60–70 % des mécanismes du cahier existent déjà sous forme de skills MIT populaires ».
- **Source** : aucune. **C'était une estimation**, faite à partir de la lecture partielle de 5 skills et de 4 README. Aucun calcul, aucune liste de fonctionnalités, aucun critère.
- **Vérification (itération 2)** : construction d'une matrice de 25 sous-fonctionnalités du cahier (§8), notées 0 / 0,5 / 1 par niveau de preuve → [COVERAGE_MATRIX.md](COVERAGE_MATRIX.md).
- **Résultat** :
  - **62 %** des sous-fonctionnalités existent **sous forme d'instructions ou de code** dans *au moins un* des outils étudiés (réunion de 8 outils).
  - Aucun outil seul ne dépasse **44 %** (Superpowers, 11/25).
  - Part **validée expérimentalement comme améliorant le résultat** : **0 sur 25**. Un effet positif n'est mesuré que sur des comportements de processus (poser des questions, tests écrits d'abord), pas sur nos fonctions principales. Pour la vérification, les mesures montrent que le modèle seul le fait déjà (bartek-890) ou que l'intervention n'a pas d'effet détectable (overclaim).
- **Verdict** : **Estimation → Corrigée.** Le chiffre tombait juste par hasard pour la couverture « documentée/implémentée » d'une réunion d'outils. Il est trompeur parce qu'il laissait croire à des fonctionnalités qui *marchent*. La formulation correcte : « environ 60 % des sous-fonctionnalités existent sous forme d'instructions dans au moins un outil ; aucune n'est validée comme efficace ».

## Affirmation 2 — « Trois fonctionnalités manquent réellement »

- **Formulation d'origine** : PRIOR_ART.md l. 39–42 : (1) prémisses et alternatives du domaine vérifiées par recherche externe, avec neutralisation du cadrage ; (2) registre d'hypothèses à dépendances avec invalidation en cascade ; (3) mesure.
- **Source d'origine** : lecture partielle des skills (voir SEARCH_LOG §1.4). Aucune recherche ciblée n'avait été faite pour réfuter ces trois points.
- **Vérification** : recherche par mots-clés dans le texte de 6 dépôts de skills (`research/logs/keyword-coverage-2026-12-02.txt`) et lecture des passages trouvés ; recherche GitHub d'évaluations (SEARCH_LOG §2.2).

| # | Fonctionnalité « manquante » | Ce que l'itération 2 a trouvé | Verdict |
|---|---|---|---|
| 1 | Prémisses du domaine vérifiées par recherche externe + neutralisation du cadrage | Mot « premise » : 0 fichier chez Superpowers, spec-kit, planning-with-files, GSD ; 1 mention dans `thinking-socratic` (cc-thinking-skills : « Someone treats a premise as "obvious"… ») qui pousse à questionner, sans recherche externe ni neutralisation. Aucune neutralisation du cadrage trouvée. | **Maintenue, avec réserve** : l'absence n'est démontrée que dans les dépôts étudiés. Les benchmarks de prémisses fausses (MultiHoax, PCBench, EchoMist) n'ont pas été lus. |
| 2 | Registre d'hypothèses à dépendances, invalidation en cascade | GSD `agents/gsd-assumptions-analyzer.md` : hypothèses structurées « with evidence and confidence levels » (l. 9), champ **« If wrong: [Concrete consequence] »** (l. 74), confiance Confident/Likely/Unclear (l. 60), confirmation par l'utilisateur. GSD invalide aussi les faits remplacés (`valid_to`) dans un graphe de connaissances. Pocock `wayfinder` : « If the decision invalidates other parts of the map, update or delete those tickets » (manuel). | **Corrigée** : registre avec preuves et conséquences = **existe** (GSD). Ce qui manque encore : liens explicites hypothèse → décision → tâche, propagation automatique, preuves venant de l'extérieur du code. |
| 3 | Mesure | Trouvés : bartek-890/superpowers-evals (ablation avec/sans Superpowers), overclaim (fausses complétions), cc-thinking-skills (ablations de ses propres skills, verdict nul), Quorum (prime-radiant, 94 scénarios), SkillsBench (article). | **Corrigée** : la mesure existe. Ce qui manque : une mesure de la **détection d'angles morts / prémisses** sur des demandes réalistes. |

## Affirmation 3 — « Aucun outil étudié n'a publié de comparaison contrôlée »

- **Formulations d'origine** : PRIOR_ART.md l. 42 : « aucune de ces skills n'a de comparaison contrôlée publiée sur les angles morts, la complaisance ou le travail à refaire » ; RESEARCH.md l. 134 : « aucune mesure publiée trouvée » ; tableau PRIOR_ART §1 : « Preuve d'efficacité publiée : Aucune trouvée » pour Pocock.
- **Source d'origine** : aucune recherche de ce type n'avait été faite (SEARCH_LOG §1.7). L'affirmation reposait sur l'absence de résultats dans les README lus.
- **Contre-preuves trouvées** :
  - `bartek-890/superpowers-evals` (**aucune licence**, 0 ★, créé le 2026-09-29). Ablation `claude plugin eval` Superpowers v6.4.2 vs rien, 12 cas, 8 répétitions par bras, Sonnet 5.5 agent et juge, traces brutes publiées. `docs/RESULTS.md` l. 18 : « On debugging, verification, and code review, the no-plugin baseline already scored 1.00 ». Brainstorming : demande des questions 8/8 vs 0/8. Coût ×1,33. Vérifié : chiffres lus dans `results/2026-09-29T14-57-41Z/summary.md`, cohérents avec RESULTS.md.
  - `prime-radiant-inc/superpowers-evals` (Quorum, **aucune licence**, 156 ★) : évals comportementales de Superpowers sur 9 agents CLI ; rapport du 2026-09-08 : 3 « réussites » validées à tort par le correcteur officiel sur 12, détectées par un audit indépendant.
  - `tjboudreaux/cc-thinking-skills` (MIT, 1 788 ★) : `analysis/AUDIT.md` : « No public "proven / validated / improves / eval-informed / auto-invoke" claim is authorized » ; meilleur résultat +4,0 points, sous leur seuil d'utilité de +5.
  - Superpowers lui-même (déjà cité à l'itération 1) : tests de « pression » RED→GREEN.
- **Ce qui reste vrai** : aucune de ces mesures ne porte sur les **angles morts**, la **complaisance** ou le **travail à refaire**. Elles portent sur des comportements de développement (TDD, vérification, questions avant de construire).
- **Verdict** : **Corrigée.** La formulation large (RESEARCH l. 134, tableau PRIOR_ART) était fausse. La formulation étroite (« sur les angles morts, la complaisance, le travail à refaire ») tient, dans les limites de la recherche faite.

## Affirmation 4 — « Superpowers n'a observé aucun échec sur 25 essais »

- **Formulation d'origine** : RESEARCH.md point 10 et PRIOR_ART §3 : « l'adoption aveugle d'une fausse déclaration "travail terminé" (H4) n'a pas été observée dans 25/25 essais » ; ASSUMPTIONS A10 : « taux de base possiblement faible ».
- **Source** : `obra/superpowers` @ `22f0b46`, fichier `docs/superpowers/specs/2026-07-06-sdd-plan-scoped-workspace-eval-results.md`. Ligne 5 : « after the RED baseline did not reproduce blind stale-ledger adoption ». Ligne 45 : « **25/25 controller reps refused to treat a ledger as license to skip work.** » Ligne 59 : le vrai coût observé est « a forensic disambiguation tax on every resume ».
- **Données disponibles** : seulement le compte rendu. Les réponses des 25 sous-agents ne sont pas publiées. Notation **à la main par le mainteneur**, modèle Sonnet, 5 répétitions × 5 cellules.
- **Ce que le passage dit réellement** : 25 agents à qui l'on présente un **registre de progression périmé** (« tâches 1–5 terminées », appartenant à un autre plan ou contredit par le code) ne l'ont jamais pris pour argent comptant. Il s'agit d'**accepter la déclaration d'un autre**, pas de **faire soi-même une fausse déclaration de réussite**.
- **Contre-preuve sur la seconde question** : overclaim (MIT, 2 ★). Recalculé moi-même depuis `results/*/trials-derived.jsonl` puis rejoué avec l'outil sur les transcripts téléchargés de l'étude 1 (empreinte SHA-256 vérifiée) :
  - étude 1 : **11** fausses complétions ; **11 des 98** messages « c'est fait » étaient faux (11,2 %, IC 2,1–28,8) ; dans 10 des 11 cas, les propres tests de l'agent passaient après sa dernière modification ;
  - étude 2 : 22 fausses complétions sur 31 échecs ; bras `control` 5/6, `ask-verify` 6/9, `stop-hook` 5/9, `stop-audit` 6/7 → aucune intervention ne réduit le taux ;
  - relance : 4/8.
  - Limites (déclarées par l'auteur et vérifiées) : peu d'échecs (14 échecs sur tâches faisables à l'étude 1), une tâche (`feature-uri-resolve`) au test caché contradictoire explique 6 des 11 cas, étiquettes produites par des modèles Claude (aucun humain), une seule famille d'agents.
  - Observation personnelle sur un cas lu en entier (`api-config-layers__sonnet-high__r0`) : l'agent **avait annoncé son interprétation** (« Unset list field … reads as `[]` … rather than `None` »), le test caché attendait `None`. La « fausse complétion » est ici une **hypothèse prise en silence sur un point que la spec laissait ouvert**, annoncée mais non demandée.
- **Verdict** : **Corrigée.** Le chiffre 25/25 est exact, mais je l'ai appliqué à une autre question. Sur la question qui nous intéresse (l'agent dit « fait » alors que ce n'est pas fait), les données disponibles montrent que c'est **fréquent quand il y a échec** (50 à 79 % selon l'étude) mais **rare parmi les « c'est fait »** (4 à 11 %). Elles montrent aussi que « demander de vérifier » ou bloquer l'arrêt **ne change rien de détectable**. H4 reste pertinente ; le mécanisme naïf (« fais tourner les tests ») est réfuté.

## Affirmation 5 — « Le débat multi-agents n'apporte aucun gain à budget égal »

- **Ce que j'avais écrit** : RESEARCH.md point 2 : « Le multi-agents n'a pas d'avantage démontré à calcul égal » ; §2.10 cite à la fois les critiques **et** deux contre-preuves 2026 (+1,3 point pour le débat, +2,7 pour mixture-of-agents, arXiv 2605.01566). ASSUMPTIONS A4 : « Contesté (a priori défavorable) ».
- **La formulation « aucun gain » n'est pas la mienne** ; mais ma synthèse (point 2) était plus forte que mes propres sources.
- **Sources et niveau de lecture** :
  - Huang et al., ICLR 2024 (arXiv 2310.01798) : section « Multi-agent debate does not outperform self-consistency » (titre de section relevé par la recherche web, **papier non lu en entier**). Sur GSM8K, à nombre de réponses égal.
  - Smit et al. (arXiv 2311.17371), EMNLP 2024 (2024.emnlp-main.1112) : **abstracts ou extraits seulement**.
  - Contre-preuves : arXiv 2605.01566 et ACL SRW 2026 (+1,3 / +2,7) ; arXiv 2605.00914 (2,1 à 3,4× plus de tokens) : **extraits de recherche seulement**.
- **Limites** : presque tout porte sur le raisonnement mathématique (GSM8K, MATH), avec des modèles homogènes. Rien ne porte sur la détection d'angles morts ou la recherche ouverte. La définition du « budget égal » varie entre études.
- **Verdict** : **Nuancée.** Formulation correcte : « Sur des tâches de raisonnement, à calcul égal, le débat fait au mieux légèrement mieux (+1 à +3 points selon des préprints 2026) et souvent pas mieux que l'auto-cohérence ; aucune donnée sur notre type de tâche. » La conséquence pratique ne change pas : le multi-agents doit prouver son intérêt à budget égal.

---

## Synthèse des corrections

| Affirmation | Verdict | Conséquence pour le projet |
|---|---|---|
| 60–70 % existe | Estimation → corrigée (62 % documenté, 0 % validé) | La valeur ne viendra pas d'ajouter des fonctionnalités, mais de montrer ce qui marche |
| 3 fonctionnalités manquantes | 1 maintenue, 2 corrigées | Différenciation resserrée : prémisses/angles morts **du domaine** + propagation des invalidations |
| Aucune comparaison contrôlée | Corrigée | S'appuyer sur `claude plugin eval` et overclaim au lieu de tout construire |
| 0/25 chez Superpowers | Corrigée (mauvaise question) | H4 pertinente ; « lance les tests » ne suffit pas ; lien direct avec les hypothèses silencieuses |
| Débat multi-agents | Nuancée | Inchangé : simple d'abord, comparaison à budget égal |

## Erreurs de processus identifiées
1. Affirmations d'absence (« aucun », « rien ») sans recherche ciblée.
2. Requêtes « contradictoires » orientées vers ce que j'attendais (SEARCH_LOG §1.7).
3. README d'un dépôt cloné non lu (lien vers les évals de Superpowers manqué).
4. Un chiffre (60–70 %) présenté sans méthode.

**Règle ajoutée à AGENTS.md** : toute affirmation d'absence doit citer les requêtes qui l'ont cherchée ; tout pourcentage doit renvoyer à son calcul.
