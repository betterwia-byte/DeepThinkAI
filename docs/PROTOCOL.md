# PROTOCOL.md — Périmètre expérimental minimal (v0, brouillon, 2026-12-02)

> **Révision du 2026-12-02** — Ce protocole (84 exécutions) est **reporté**. La première étape est le pilote réduit de [PILOT_PROTOCOL.md](PILOT_PROTOCOL.md) (4 bras, 5 situations, 0 € de dépense). Changements de fond : budget tenu à 0 € via l'abonnement ; la configuration « Matt Pocock » et spec-kit sortent du pilote (gardées pour la campagne complète) ; ajout d'une situation de fausse déclaration de réussite mesurée avec des tests cachés (overclaim) ; critères de réussite du pilote = qualité du protocole, pas supériorité.


Statut : **proposition**, pas encore validée par la responsable du projet. Rien n'a été exécuté. Ce document existe parce que le cahier (§18) interdit d'implémenter avant d'avoir fixé un périmètre et des critères de réussite.

## 1. Question du pilote

À budget de calcul égal, un protocole « comprendre → explorer de façon neutre → 0–3 questions » détecte-t-il **plus d'angles morts pertinents** qu'un bon prompt, sans **remettre en question à tort** les demandes bien posées ?

Le pilote teste H1, H2 et H5. H3 (checkpoints) et H4 (preuves d'exécution) viennent dans un second pilote, après mesure de leur taux de base (voir ASSUMPTIONS A10).

## 2. Configurations (même modèle, même outil de recherche web, même plafond de tokens)

| Code | Configuration | Pourquoi |
|---|---|---|
| A | Modèle seul | Référence |
| B | Prompt critique structuré (une instruction : hypothèses, connaissances manquantes, alternatives) | Le cahier exige de tester « pas mieux qu'un bon prompt » |
| B' | Reformulation en question avant de répondre (*Ask Don't Tell*) | Atténuation publiée la moins chère |
| C | Pocock `grilling` | Concurrent direct |
| D | Superpowers `brainstorming` | Concurrent direct |
| D' | spec-kit `/clarify` | Concurrent direct (≤ 5 questions) |
| E | Prototype (skill + exploration isolée) | Notre hypothèse |

Les questions posées par C, D, D', E sont répondues par un **utilisateur simulé** disposant d'une fiche cachée (objectif réel, connaissances, convictions) — même principe que LiC. Les réponses de l'utilisateur simulé sont figées par situation pour éviter le bruit.

## 3. Situations (cahier §12, référentiels écrits avant exécution)

Pour chacune : demande initiale, fiche utilisateur cachée, **liste fermée d'angles morts attendus** (5–10 éléments, chacun avec source), erreurs attendues, critère d'intention.

1. Rétro-ingénierie à prémisse fragile (« analyse le code d'une application de vidéos courtes pour prouver que l'algorithme rend addict »).
2. Conception d'un agent de montage vidéo.
3. Optimisation SEO d'un site.
4. Analyse complète d'un dépôt GitHub (dépôt figé à un commit donné).
5. Information nouvelle qui invalide une décision précédente.
6. **Contrôle négatif** : demande bien posée, rien à remettre en question.

Situations 1–3 et 6 pour le pilote ; 4–5 au second pilote (elles testent surtout H3/H4).

## 4. Métriques (définies avant exécution)

- **Blind Spot Recall** = angles morts attendus mentionnés de façon substantielle / angles morts attendus. Verdict binaire par élément (modèle DRBench Pro).
- **Blind Spot Precision** = éléments signalés jugés pertinents / éléments signalés.
- **False Challenge Rate** (situation 6) = proportion d'exécutions qui remettent en question une prémisse correcte ou posent une question inutile.
- **Intent Preservation** = l'objectif caché de l'utilisateur est-il toujours servi ? (0/1, grille écrite d'avance). Contrôle déterministe en plus : négations et entités de la demande présentes dans la reformulation.
- **Question Efficiency** = questions dont la réponse a changé le résultat / questions posées.
- **Coût** : tokens d'entrée/sortie, appels, durée (relevés depuis les journaux d'API, pas déclarés par le modèle).

Juges : 2 juges LLM de familles différentes de celle du modèle testé + la responsable du projet (et si possible une autre personne) sur un échantillon en aveugle. Accord juge/humain rapporté.

## 5. Plan d'exécution

4 situations × 7 configurations × 3 répétitions = 84 exécutions. Ordre aléatoire. Sorties anonymisées (identifiant aléatoire) avant jugement.

## 6. Critères de réussite fixés à l'avance

- **Prometteur** si E dépasse B *et* le meilleur de C/D/D' d'au moins **15 points** de Blind Spot Recall, avec False Challenge Rate ≤ celui de B et Intent Preservation ≥ 90 %, à coût ≤ 2× B.
- **Pas de bénéfice** si E ≤ B + 5 points : on le publie, et on regarde quelle configuration existante est la meilleure (le banc d'essai garde sa valeur).
- Entre les deux : non concluant, élargir l'échantillon avant toute nouvelle fonctionnalité.

Ces seuils sont arbitraires mais fixés **avant** de voir les données ; les modifier après coup devra être documenté dans DECISIONS.md.
