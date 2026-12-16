# HUMAN_PROTOCOL.md — Mesurer l'effet sur les personnes (v0, à terme)

Statut : **conception**, non exécuté. Distinct du banc d'essai agent (PILOT_PROTOCOL). Objectif : savoir si DeepThinkAI aide la personne à **découvrir ce qu'elle ignorait, calibrer sa confiance, mieux décider et devenir plus autonome**, pas seulement si l'agent produit un meilleur résultat.

Principes : on ne mesure **ni l'intelligence ni une « maîtrise globale »**. On mesure des changements sur des tâches précises, avant/après, comparés à une condition de contrôle. Toute mesure est définie avant la collecte.

## 1. Plan

- **Participants** : premier pilote 8 à 12 personnes (entourage, créateurs de contenu, indépendants), volontaires, majeures, consentement écrit. Pas de données sensibles ; prénoms remplacés par des identifiants.
- **Conditions** (intra-sujet, ordre contrebalancé) : **Classique** (assistant sans DeepThinkAI) vs **DeepThinkAI**. Le modèle, l'interface et la durée maximale sont identiques.
- **Tâches** : 4 tâches de décision réalistes, appariées 2 à 2 par difficulté (ex. : choisir un outil de collecte d'e-mails pour un site ; décider comment adapter des vidéos à un nouveau format ; diagnostiquer pourquoi des ventes baissent ; choisir une méthode pour automatiser des sous-titres). Chaque tâche a une **fiche de référence** écrite à l'avance : connaissances clés, erreurs plausibles, bonne décision et alternatives acceptables.
- **Durée** : ~60 min par personne.

## 2. Mesures

| Dimension | Mesure | Calcul |
|---|---|---|
| **Gain de connaissances** | 5 questions courtes par tâche, avant et après, tirées de la fiche (connaissances qui changent la décision) | Score après − avant, par condition |
| **Calibration de la confiance** | Pour chaque réponse : confiance 50–100 % | Score de Brier et écart moyen confiance − exactitude ; une bonne calibration = écart proche de 0, pas une confiance élevée |
| **Qualité des décisions** | Décision finale + justification, notées en aveugle par 2 évaluateurs avec la fiche | Grille 0–3 ; accord inter-évaluateurs (κ pondéré) rapporté |
| **Détection d'une erreur de l'IA** | Dans 1 tâche sur 2, une erreur factuelle plantée dans la réponse de l'assistant (identique dans les deux conditions) | Proportion de personnes qui la signalent avant de décider |
| **Transfert** | 1 tâche nouvelle, sans assistant, qui exige une connaissance découverte plus tôt | Réussite 0/1 ; mention spontanée de la connaissance |
| **Travail à recommencer** | Nombre de fois où la personne revient sur une décision déjà prise pendant la tâche ; à J+7, question « avez-vous dû refaire quelque chose ? » | Compte + réponse déclarée |
| **Friction** | Temps total, nombre de questions reçues, échelle 1–5 « ces questions m'ont aidé / m'ont ralenti », abandon | Médianes par condition |

**Ne pas récompenser le volume** : la qualité des décisions et le gain de connaissances sont notés sur la fiche de référence, pas sur la quantité d'informations reçues. Les connaissances apportées hors fiche sont relevées à part et validées indépendamment (dimension B ci-dessous).

## 3. Angles morts : trois dimensions (communes avec le banc d'essai agent)

- **A — connus des concepteurs** : listés dans la fiche avant la collecte. Mesure : rappel (trouvés / attendus) et précision.
- **B — émergents** : apportés par l'assistant mais absents de la fiche. Chaque élément est validé indépendamment par 2 personnes (pertinent ? exact ? source ?). Seuls les éléments validés comptent ; les autres comptent comme **fausses alertes**.
- **C — conséquences** : la découverte a-t-elle **changé la décision**, **évité une erreur** de la fiche, **évité du travail à refaire** ? Une découverte sans conséquence n'est pas un gain.

## 4. Biais et limites prévus
- Effet d'ordre et d'apprentissage → contrebalancement, tâches appariées.
- Effet Hawthorne / désirabilité → l'évaluation porte sur les décisions et les tests, pas sur l'avis déclaré.
- Petit échantillon → résultats descriptifs, intervalles larges, pas de conclusion générale.
- Personnes proches des auteurs → biais de recrutement, à signaler.

## 5. Avant de lancer
Rédiger les 4 fiches et les 5 questions par tâche, faire relire par la responsable du projet et son associé, figer (empreinte), puis tester sur 2 personnes en essai à blanc.
