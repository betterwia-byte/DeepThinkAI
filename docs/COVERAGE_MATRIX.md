# COVERAGE_MATRIX.md — Ce qui existe déjà, à quel niveau de preuve (2026-12-02)

Remplace l'estimation « 60–70 % » de l'itération 1 (voir AUDIT_01, affirmation 1).

## 1. Niveaux de preuve (distincts, cumulatifs seulement de D vers I)

| Code | Niveau | Critère |
|---|---|---|
| **D** | Documenté | Mentionné dans un README ou une doc. Ne prouve pas que ça existe. |
| **I** | Implémenté | Présent dans une instruction chargée à l'exécution (SKILL.md, prompt d'agent) ou dans du code. Pour une skill, le texte *est* l'implémentation. |
| **E** | Exécuté par nous | Nous l'avons fait tourner et observé. |
| **V** | Validé | Une mesure contrôlée publiée (avec/sans, données disponibles) montre un **effet positif sur le résultat**. On distingue V+ (effet positif), V0 (pas d'effet / déjà fait par le modèle seul), V– (effet négatif). |

Score de couverture d'une ligne : **1** = la fonction du cahier est couverte entièrement au niveau I par au moins un outil ; **0,5** = partiellement ; **0** = non trouvée. Une ligne sans preuve lue directement est marquée « (grep) » : trouvée par mots-clés, passage lu, fichier non lu en entier.

## 2. Outils pris en compte
SP = obra/superpowers · MP = mattpocock/skills · SK = github/spec-kit · GSD = open-gsd/gsd-core · PWF = planning-with-files · RES = outils de recherche (gpt-researcher, node-DeepResearch, STORM) · TS = cc-thinking-skills · OC = overclaim.

## 3. Matrice (25 sous-fonctionnalités issues du cahier, §8)

| ID | Sous-fonctionnalité (cahier) | Meilleure couverture trouvée | Niveau | Score | E (par nous) | V (mesure publiée) |
|---|---|---|---|---|---|---|
| U1 | Reformuler la demande, objectif réel (§8.1) | SP brainstorming « Echo their request back… what they want, who it's for, and why » ; SK clarify (taxonomie Clair/Partiel/Manquant) | I | 1 | — | — |
| U2 | Séparer faits / convictions / hypothèses / méthodes proposées (§8.1) | GSD assumptions-analyzer (hypothèses **sur le code**, pas sur les propos de l'utilisateur) | I | 0,5 | — | — |
| U3 | Ne pas transformer une proposition en exigence (§8.1) | SP : présenter les approches et laisser choisir (lu en partie) | I | 0,5 | — | — |
| E1 | Exploration dans un contexte séparé (§8.2) | MP research (« background agent… fresh context window ») ; GSD phase-researcher (grep) ; SP sous-agents | I | 1 | — | — |
| E2 | Pare-feu contre les convictions de l'utilisateur, neutralisation du cadrage (§8.2) | Non trouvé (articles : Ask Don't Tell, AC3 ; sans code publié) | — | 0 | — | — |
| E3 | Vérifier que la neutralisation ne déforme pas l'objectif (§8.2) | Non trouvé | — | 0 | — | — |
| H1 | Exploration horizontale : dimensions, perspectives, alternatives (§8.3) | STORM persona_generator (code) ; gpt-researcher `DEEP_RESEARCH_BREADTH` | I | 1 | — | — |
| H2 | Exploration verticale bornée, budget, arrêt (§8.3) | gpt-researcher `DEPTH`, node-DeepResearch budget de tokens + réponse forcée | I | 1 | — | — |
| H3 | Prémisses fausses **du domaine**, vérifiées par recherche externe (§8.3–8.5) | TS thinking-socratic mentionne les prémisses « évidentes », sans recherche externe | I | 0 | — | — |
| C1 | États de connaissance de l'utilisateur (démontré … contredit) (§8.4) | Non trouvé (GSD : confiance sur des hypothèses, pas sur les connaissances de l'utilisateur) | — | 0 | — | — |
| Q1 | Chercher soi-même avant de demander (§8.5) | MP grilling « Finding facts is your job, never the user's » ; SP « Look Before You Ask » | I | 1 | — | — |
| Q2 | Peu de questions, à fort impact, avec plafond (§8.5) | SK clarify (≤ 5, impact) ; SP (une à la fois, seulement si ça change ce qui est construit) | I | 1 | — | V+ processus seulement : SP pose des questions 8/8 vs 0/8 sur une demande vague ; pas de sur-questionnement sur 2 cas négatifs (bartek-890). Effet sur la qualité finale non mesuré. |
| Q3 | Pouvoir passer les questions / refuser la nouvelle direction (§8.5) | SP « Or if you'd rather I just dive in, say so » | I | 1 | — | — |
| Q4 | Expliquer l'intérêt de chaque question (§8.5) | SP « Say why you're asking » | I | 1 | — | — |
| R1 | Registre d'hypothèses avec statut, preuve, conséquence (§8.6) | GSD assumptions-analyzer (« Evidence », « If wrong », Confident/Likely/Unclear) ; PWF findings.md | I | 0,5 | — | — |
| R2 | Dépendances hypothèse → décision → tâche, invalidation en cascade (§8.6) | MP wayfinder (mise à jour manuelle) ; GSD `valid_to` sur faits remplacés (grep) | I | 0,5 | — | — |
| R3 | Préserver le travail valide en changeant de direction (§8.6) | MP wayfinder (partiel) | I | 0,5 | — | — |
| K1 | Points de contrôle avec conditions explicites de réévaluation (§8.7) | GSD vérification par phase ; SP (partiel) | I | 0,5 | — | — |
| K2a | Repartir d'un contexte propre (§8.7) | GSD exécuteurs à contexte neuf ; SP sous-agents ; PWF réinjection | I | 1 | — | — |
| K2b | Reset **déclenché par une invalidation** (§8.7) | Non trouvé (AC3 : article, pas de code) | — | 0 | — | — |
| X1 | Distinguer plan / tenté / exécuté / réussi / validé (§8.8) | SP verification « no completion claims without fresh verification evidence » ; OC étiquette complete/partial/incomplete | I | 0,5 | **E** (OC `classify`) | V0 : vérification déjà faite par le modèle seul (bartek-890, 1,00 sans plugin) |
| X2 | Journal de preuves issu des outils (§8.8) | OC lit les transcripts (éditions, tests, codes de retour) | I | 0,5 | **E** (OC `scan`, étude 1 rejouée) | — |
| X3 | Ne pas croire un rapport d'agent délégué (§8.8) | SP « Agent reports success → Check VCS diff » | I | 1 | — | V0 : 25/25 sans problème (SP), mais sur une autre question (AUDIT_01 §4) |
| A1 | Audit de direction : bon problème ? (§8.9) | SP « Re-read plan → Create checklist » (partiel) | I | 0,5 | — | — |
| A2 | Audit d'exécution : exigences non couvertes (§8.9) | GSD verifier ; SP ; OC hook `audit` | I | 1 | — | **V0** : le hook d'audit change le texte du rapport, pas le résultat ; FCR 6/7 vs contrôle 5/6 (overclaim, étude 2) |

## 4. Calcul

- Somme des scores = 1+0,5+0,5+1+0+0+1+1+0+0+1+1+1+1+0,5+0,5+0,5+0,5+1+0+0,5+0,5+1+0,5+1 = **15,5 sur 25 = 62 %**.
- C'est la couverture d'une **réunion de 8 outils**, au niveau **I** (instructions ou code présents). Personne n'utilise ces 8 outils ensemble.
- Par outil seul : Superpowers = U1 1 + U3 0,5 + E1 1 + Q1 1 + Q2 1 + Q3 1 + Q4 1 + K1 0,5 + K2a 1 + X1 0,5 + X3 1 + A1 0,5 + A2 1 = **11/25 (44 %)**. Les autres outils sont chacun **en dessous de 30 %** (ordre de grandeur seulement : les lignes ont été notées pour le *meilleur* outil, pas pour chacun).
- **Exécuté par nous** : 2/25 (X1, X2, via overclaim).
- **Validé avec effet positif sur le résultat** : **0/25**. Un effet positif n'est validé que sur un **processus** (Q2 : poser des questions). Trois lignes ont des mesures montrant **pas d'effet** (X1, X3, A2).

## 5. Lecture

1. « Ce qui existe » est surtout du **texte d'instructions**. Les mesures disponibles (bartek-890, overclaim, cc-thinking-skills) montrent que ce texte change souvent le **processus** (poser des questions, écrire le test d'abord, lister ce qui n'est pas vérifié) sans changer le **résultat**.
2. Les zéros sont concentrés sur ce qui fait l'objectif d'DeepThinkAI : **E2, E3, H3, C1, K2b**, c'est-à-dire l'exploration indépendante du cadrage de l'utilisateur, les prémisses du domaine et la réorientation déclenchée par une invalidation.
3. Limites de cette matrice : notation faite par moi seul, à partir de lectures partielles (voir SEARCH_LOG §2.4). Un second notateur (La responsable du projet ou son associé) devrait noter les mêmes 25 lignes ; leur désaccord donnerait la fiabilité du chiffre.
