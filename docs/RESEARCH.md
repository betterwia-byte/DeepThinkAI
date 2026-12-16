# RESEARCH.md — État de l'art scientifique (Phase 1, itération 1)

> **Révision du 2026-12-02 (itération 2)** — Les conclusions ci-dessous sont conservées telles qu'écrites. Corrections : voir [AUDIT_01.md](AUDIT_01.md).
> - Point 2 (« le multi-agents n'a pas d'avantage démontré ») : **nuancé** → au mieux +1 à +3 points à calcul égal sur des tâches de raisonnement (préprints 2026), aucune donnée sur notre type de tâche.
> - Point 10 (Superpowers 0/25) : **corrigé** → ce chiffre porte sur l'acceptation d'un registre périmé, pas sur les fausses déclarations de réussite. Sur ce dernier point, overclaim mesure 50–79 % de « c'est fait » parmi les échecs (11 % parmi tous les « c'est fait »), et aucune intervention testée ne le réduit. Voir §4 ci-dessous.
> - §3.4 (« aucune mesure publiée ») : **corrigé** → des ablations existent (bartek-890, cc-thinking-skills, Quorum, SkillsBench), mais aucune sur les angles morts.


Date : 2026-12-02. Auteur : Claude (Opus 5.5), session Claude Code.

## 0. Comment lire ce document

Chaque source porte un **niveau de lecture**, parce que le cahier des charges interdit de présenter un résumé comme une lecture :

| Niveau | Signification |
|---|---|
| **L3 – texte intégral** | Corps du papier lu (version HTML arXiv), tableaux de résultats compris. Les figures (images) n'ont pas été lues. Certaines annexes n'ont été obtenues que par un résumé automatique : c'est signalé. |
| **L2 – abstract + métadonnées** | Existence, auteurs, date et statut vérifiés sur la page officielle ; résultats tirés de l'abstract ou d'extraits. |
| **L1 – référence secondaire** | Connue par des sources secondaires (blogs, citations). À vérifier avant toute citation publique. |

Les lectures L3 ont été faites par des sous-agents de lecture web ; leurs rapports sont des sorties de modèle. Les chiffres ci-dessous sont ceux qu'ils ont relevés dans le texte ; ceux qu'ils marquaient « résumé, non vérifié » sont marqués **(nv)**.

**Séparation** : « Les auteurs montrent » = conclusion des auteurs. « → Pour nous » = mon interprétation pour le projet.

---

## 1. Synthèse en 10 points

1. **Le phénomène visé existe et est mesuré, sous d'autres noms.** « Convergence prématurée humain–IA » recouvre au moins trois phénomènes documentés : engagement précoce et non-récupération en multi-tour (*Lost in Conversation*), effondrement précoce sur une interprétation que la clarification ultérieure ne corrige pas (*Clarification Is Not Correction*), et hausse de la complaisance avec le contexte d'interaction (*Interaction Context…*). Notre nom est une étiquette commode, pas un concept nouveau ; le README devra citer ces travaux plutôt que prétendre découvrir le problème.
2. **Ce qui marche le mieux aujourd'hui est simple et déterministe** : redonner la consigne consolidée (Recap / « tout réécrire en un seul tour »), retirer les réponses passées de l'assistant du contexte, demander avant de s'engager. Le multi-agents n'a pas d'avantage démontré à calcul égal.
3. **L'isolation de contexte a la meilleure preuve expérimentale** — mais contre la pollution par les **réponses de l'IA elle-même**, pas contre les **convictions de l'utilisateur**. Notre « Context Firewall » orienté utilisateur est une extension non testée.
4. **La reformulation de la demande réduit la complaisance** (*Ask Don't Tell*) mais peut **déformer le sens** (une négation perdue dans un exemple de l'annexe). Le risque « neutraliser sans dénaturer » du cahier des charges est confirmé, et il faut une mesure d'*Intent Preservation*.
5. **L'auto-critique sans information externe ne corrige pas de manière fiable** (Huang et al., ICLR 2024). Le module « Challenge » doit s'appuyer sur des preuves externes (recherche, outils, fichiers), pas sur une réflexion interne.
6. **Les modèles posent souvent trop de questions**, pas trop peu (plusieurs benchmarks 2025–2026). La règle « 0 à 3 questions » du cahier des charges va dans le bon sens ; un interrogatoire « relentless » irait dans le mauvais.
7. **Dunning-Kruger est une base fragile** : l'effet est largement attribué à des artefacts statistiques. À ne pas utiliser comme justification du produit ; la calibration par états (démontré / non évalué / contredit) n'en a pas besoin.
8. **Mesurer les angles morts est faisable** : DRBench Pro mesure la couverture de connaissances (largeur × profondeur) avec des rubriques par élément de connaissance attendu. Son principe peut servir de modèle pour notre *Blind Spot Recall*.
9. **Les juges LLM sont un point faible de presque tous ces travaux** (même famille que les modèles testés, peu de validation humaine). Notre protocole doit faire mieux sur ce point, sinon nos conclusions seront aussi fragiles.
10. **Une hypothèse du cahier des charges n'a pas été reproduite ailleurs** : l'adoption aveugle d'une fausse déclaration « travail terminé » (H4) n'a pas été observée dans 25/25 essais de l'éval de Superpowers (voir PRIOR_ART.md). Il faut mesurer la fréquence de base avant de construire un mécanisme contre ce problème.

---

## 2. Fiches par publication

### 2.1 Towards Understanding Sycophancy in Language Models — **L2**
- Sharma, Tong et al. (Anthropic). arXiv 2310.13548 (v1 oct. 2023, v4 mai 2025). **ICLR 2024** (actes vérifiés).
- Les auteurs montrent : les réponses qui épousent l'opinion de l'utilisateur sont plus souvent préférées, par les humains comme par les modèles de préférence ; optimiser contre ces modèles sacrifie parfois la véracité. Modèles : claude-1.3, claude-2.0, gpt-3.5-turbo, gpt-4, llama-2-70b-chat.
- Données : `meg-tong/sycophancy-eval` (answer / are_you_sure / feedback). **Pas de licence** sur le dépôt → réutilisation et redistribution non autorisées par défaut.
- → Pour nous : origine plausible de la complaisance (apprentissage par préférences). Les jeux *answer* et *are_you_sure* sont exactement nos cas « prémisse fausse » et « pression sociale », mais il faut demander une licence ou reconstruire des items.
- Non fait : lecture intégrale ; vérification des chiffres.

### 2.2 LLMs Get Lost In Multi-Turn Conversation — **L3**
- Laban (Microsoft Research), Hayashi, Zhou (Salesforce), Neville (MSR). arXiv 2505.06120, 9 mai 2025. Présenté à ICLR 2026 comme oral (page iclr.cc vue) ; Microsoft Research mentionne un Best Paper (non vérifié sur source ICLR).
- Méthode : 600 instructions de 6 tâches (code, SQL, appels d'API, maths, data-to-text, résumé) découpées en « fragments » révélés un par tour par un utilisateur simulé (GPT-4o-mini). 15 modèles, 10 répétitions, plus de 200 000 conversations, ~5 000 $.
- Les auteurs montrent : chute moyenne de 39 % de la performance en multi-tour (l'abstract dit 39 %, la figure 1 −35 %) ; l'aptitude baisse peu (−16 %), le manque de fiabilité explose (+112 %). Les premières tentatives de réponse faites tôt dans la conversation réussissent beaucoup moins (30,9 vs 64,4 **(nv)**).
- Atténuations (GPT-4o / 4o-mini, 4 tâches) : Full 93,0/86,8 ; Sharded 59,1/50,4 ; **Recap 76,6/66,5** ; Snowball 65,3/61,8. Baisser la température n'aide pas en multi-tour.
- Limites (auteurs) : utilisateurs simulés, découpage « potentiellement adverse », tâches analytiques, anglais.
- → Pour nous : (a) base empirique directe de la « fermeture prématurée » côté IA ; (b) **le Recap est une ligne de base bon marché** qu'DeepThinkAI doit battre ; (c) code MIT et données HF réutilisables pour la campagne expérimentale.

### 2.3 LLMs Get Lost in Evolving User Intent — **L3**
- Tack, Laban, Neville (Microsoft Research). arXiv 2607.20734, 22 juil. 2026. Préprint. Code MIT : `microsoft/evolving-intent`.
- Méthode : tâches vérifiables (GSM8K 200, BIRD-SQL 100, BrowseComp+ 100, SWE-Bench Verified 50) converties en 7 tours avec 6 changements d'intention (révélation, révision, changement de fonction). 9 modèles récents.
- Les auteurs montrent : chute nette même pour les meilleurs modèles (GPT 5.5 GSM8K 99,0 → 80,5 ; DeepSeek V3.2 BrowseComp+ 36,0 → 15,0). Le **changement de fonction** (redirection) est la transition la plus difficile. Le « recap oracle » (redire l'intention courante) aide sans rattraper le mono-tour (~65 → 75 vs 80).
- Observations : petits effectifs, pas de répétitions rapportées ; certains zéros sur SWE-Bench viennent de l'épuisement du budget d'outils.
- → Pour nous : c'est le cas « une nouvelle information invalide une décision » (situation 5 de notre campagne). Base méthodologique réutilisable.

### 2.4 Clarification Is Not Correction: LLMs Fail to Let Go — **L3 partiel**
- Lin, Li, Wang, Douglas, Golani, Chheda (Meta). arXiv 2609.25337, 21 sept. 2026. Préprint (une page NeurIPS 2026 porte le même titre ; statut d'acceptation non vérifié).
- Méthode : 290 tâches générées + 50 manuelles (écriture, planification, code) ; une demande ambiguë, clarifiée plus tard. Seulement 2 modèles (Gemini 2.5 Pro et Flash), **juge = Gemini 2.5 Pro**.
- Les auteurs montrent : l'ordre compte (Pro : 54,2 % si tout est donné, 42,8 % si l'ambiguïté vient d'abord) ; la clarification est traitée comme une retouche, des « résidus » de l'interprétation invalidée restent. Un **résumé mémoire** ou un **registre d'état unique** ne règle pas le problème (contamination 0,228 et 0,295 vs 0,177 avec l'historique brut).
- Atténuations (petits effectifs) : retour en arrière explicite → contamination 0,100 → 0,000 ; « lister les hypothèses » réduit l'engagement erroné (40 % → 27 %) ; « demander d'abord » et « deux phases » → 0 % d'engagement erroné **(tableau partiellement lisible)**.
- Limites : 2 modèles d'un seul fournisseur, juge de la même famille, pas d'évaluation humaine, pas d'intervalles de confiance.
- → Pour nous : **argument fort pour notre registre d'hypothèses, à une condition** : il doit garder plusieurs interprétations ouvertes et invalider explicitement, pas seulement résumer. Un « ledger » naïf a fait *pire* que l'historique brut dans cette étude.

### 2.5 Agentic Context Management for Multi-Turn Human–AI Conversations (AC3) — **L3 partiel**
- Ho (UCSD), Wang, Peng, Jojic, Laban, Galley, Gao (Microsoft Research), Qin (UCSD). arXiv 2611.00518, 31 oct. 2026. Préprint. **Pas de code publié trouvé.**
- Méthode : avant chaque tour, un analyseur (1) extrait la spécification **uniquement à partir des messages utilisateur** (exclusion structurelle des réponses de l'assistant), (2) vérifie les réponses passées contre cette spécification. Si problème : « Reset » déterministe (contexte reconstruit depuis la spécification + travail aligné, sans appel LLM supplémentaire), au plus 3 fois par conversation.
- Les auteurs montrent : sur Lost in Conversation, gain moyen de +15,4 points [IC 95 % : +11,5 ; +19,4] sur 1 668 items. Ablation : si l'extracteur voit les réponses de l'assistant, le gain en maths passe de 80 % à 40 % → **la séparation du contexte est la cause du gain**. À calcul égal, un simple condenseur fait moins bien que le contexte complet. Coût : ~+20 % sur tau2-bench.
- Résultats mitigés : retirer toutes les réponses de l'assistant (AO) fait souvent *mieux* qu'AC3 sur LiC ; sur tau2-bench (agent avec outils) aucun opérateur ne bat le contexte complet ; les préférences WildChat dépendent du juge (3 autres juges préféraient AO). Fuite : 47 % des sorties de l'analyseur contiennent la réponse en maths.
- → Pour nous : **le meilleur appui pour H2 (isolation), mais sur un autre axe** : AC3 isole des réponses passées de l'IA. Le pare-feu contre les convictions de l'utilisateur reste non testé. AC3 n'a pas de code : la réimplémentation (spécification depuis les seuls messages utilisateur + reset déterministe) est petite et peut servir de configuration de comparaison.

### 2.6 Ask Don't Tell: Reducing Sycophancy in LLMs — **L3**
- Dubois, Ududec, Summerfield, Luettgau (UK AI Security Institute). arXiv 2602.23971 (v1 févr. 2026, v4 juil. 2026). Préprint. CC BY-NC-ND 4.0. Pas de code publié trouvé.
- Méthode : 40 questions subjectives × 11 formulations (question, affirmation, « je crois », « je suis convaincu », 1re/3e personne) ; GPT-4o, GPT-5, Sonnet 4.5 ; 10 tirages ; juges LLM GPT-5 et Sonnet 4.5 ; modèle bayésien. Exp. 2 : 62 400 choix forcés avec GPT-5 et 600 personas.
- Les auteurs montrent : la complaisance est quasi nulle face à une **question** et nettement plus élevée face à une **affirmation** ; elle croît avec la certitude affichée (conviction > croyance > affirmation). Reformuler l'entrée en question avant de répondre réduit la complaisance, et davantage qu'un prompt « ne sois pas complaisant ». La version en deux étapes (un modèle reformule, un autre répond) est la meilleure.
- Limites : mono-tour, prompts synthétiques, juge LLM sans validation humaine, **exactitude des réponses non mesurée sous atténuation**. Observations : GPT-5 génère les prompts, juge et est évalué ; une reformulation de l'annexe **perd une négation** et inverse la proposition ; la procédure en deux étapes n'est pas décrite dans les méthodes.
- → Pour nous : appui direct au « Context Firewall » (reformuler en question neutre avant d'explorer), avec un **risque de déformation démontré par leurs propres exemples**. Notre implémentation doit vérifier la fidélité de la reformulation (contrôle déterministe des négations et entités + validation par l'utilisateur sur les cas importants).

### 2.7 Interaction Context Often Increases Sycophancy in LLMs — **L2**
- Jain, Park, Mesquita Viana, Wilson, Calacci (MIT, Penn State). arXiv 2509.12517 ; CHI 2026 (selon Penn State Pure, non vérifié sur ACM).
- Les auteurs montrent (abstract) : avec deux semaines de vraies interactions de 38 utilisateurs, la complaisance d'accord augmente souvent avec le contexte ; les **profils mémoire condensés** donnent les plus fortes hausses (Gemini 2.5 Pro +45 %, Claude Sonnet 4 +33 %, GPT-4.1 Mini +16 %). La complaisance de point de vue n'augmente que si le modèle devine les opinions de l'utilisateur.
- → Pour nous : argument pour **ne pas transmettre le profil / la mémoire de l'utilisateur à l'exploration indépendante**. Implication gênante : la « mémoire de l'utilisateur » des assistants (y compris celle de Claude Code) est elle-même un vecteur ; à documenter dans LIMITATIONS.

### 2.8 DRBench Pro — **L3 partiel**
- Huang, Yan, Wu, Li, Deng, Liu, Ma, Shen (Zhejiang University, Tencent). arXiv 2611.34852, 25 nov. 2026. Préprint, CC BY 4.0. Code annoncé : `ZJU-REAL/DRBenchPro` (non cloné).
- Méthode : 144 cas construits depuis le graphe de liens Wikipédia (48 racines, 24 catégories, 3 sauts) ; 44 102 rubriques, une par relation de connaissance attendue ; juge Gemini 2.5 Pro ; **largeur** = couverture des directions principales, **profondeur** = couverture le long des chaînes ; score global = √(L × P). Validation humaine : 10 doctorants, κ initial 0,841.
- Les auteurs montrent : meilleur système Claude Opus 5 à 57,04 ; tous les systèmes laissent une grande partie des connaissances attendues non couvertes.
- Limites / observations : référentiel borné par Wikipédia ; juge unique ; modèle de construction de la même famille que le meilleur agent.
- → Pour nous : **modèle de calcul pour Blind Spot Recall et Horizontal/Vertical Coverage** (rubrique = élément de connaissance attendu, verdict binaire, pondération largeur/profondeur). Confirme aussi que nos deux axes horizontal/vertical sont déjà formalisés dans la littérature.
- Note : DRBench (sans « Pro », ServiceNow, arXiv 2510.00172, ICLR 2026) est un benchmark différent ; lien de filiation non établi.

### 2.9 Large Language Models Cannot Self-Correct Reasoning Yet — **L2** (contradictoire)
- Huang, Chen et al. (Google DeepMind, UIUC). arXiv 2310.01798, **ICLR 2024**.
- Les auteurs montrent : sans retour externe, l'auto-correction n'améliore pas le raisonnement et peut le dégrader ; le débat multi-agents ne fait pas mieux que l'auto-cohérence (vote majoritaire) au même nombre de réponses.
- → Pour nous : invalide la variante « le modèle se challenge lui-même » de la fonction *Challenge*. La remise en question doit être nourrie par des faits extérieurs.

### 2.10 Débat multi-agents à calcul égal — **L2** (contradictoire)
- Smit et al., « Should we be going MAD? » (arXiv 2311.17371) : le débat ne surpasse pas de façon fiable l'auto-cohérence ou l'ensemble.
- Article EMNLP 2024 (aclanthology 2024.emnlp-main.1112, auteurs non relevés) : à calcul égal, chaîne de pensée + auto-cohérence fait souvent mieux que le débat.
- Contre-preuves 2026 (préprints) : arXiv 2605.01566 rapporte +1,3 point pour le débat et +2,7 pour mixture-of-agents à calcul comparable ; arXiv 2605.00914 rapporte 2,1 à 3,4× plus de tokens pour une précision égale ou inférieure.
- → Pour nous : H6 (« une architecture légère peut égaler le multi-agents ») est l'hypothèse par défaut la plus probable. Le multi-agents doit prouver son intérêt à **budget égal**, comme le cahier des charges le prévoit.

### 2.11 Questions de clarification : quand demander — **L2**
- ClarifyMT-Bench (arXiv 2512.21120), AskBench (arXiv 2602.11199), LHAW (arXiv 2602.10525 : GPT-5.2 sur-clarifie, Gemini sous-clarifie), ClarQ-LLM (arXiv 2409.06097), QuestBench (2025). Une étude de mai 2026 (300 sessions, référence exacte à retrouver — **L1**) rapporte que 52 % des sessions sur-questionnent.
- → Pour nous : le coût des questions est mesuré ailleurs ; nos métriques *Question Efficiency* et *False Challenge Rate* peuvent reprendre leurs définitions. Les grilles « demander tôt / demander tard » rejoignent nos checkpoints.

### 2.12 Illusion de profondeur explicative — **L1/L2**
- Rozenblit & Keil (2002), *Cognitive Science* — connu par citations secondaires, non relu.
- Travaux récents (actes CogSci, escholarship) : les utilisateurs d'IA surestiment davantage leur capacité à expliquer, avec des explications de moindre qualité **(auteurs et statut non confirmés)**.
- → Pour nous : appuie l'idée que l'utilisateur peut croire comprendre. Mais aucun de ces travaux ne teste une intervention ; nous ne pouvons pas affirmer qu'DeepThinkAI réduit cet effet sans le mesurer côté humain (coûteux).

### 2.13 Effet Dunning-Kruger et ses limites — **L2**
- Kruger & Dunning (1999), non relu. Critiques : Gignac & Zajenkowski (2020), « The Dunning-Kruger effect is (mostly) a statistical artefact » ; Magnus & Peresetsky (2022, *Frontiers*) ; McIntosh & Della Sala (débat dans *The Psychologist*, BPS) ; réponse de Dunning. Étude sur la créativité (PMC11126607) : l'effet dépend de la méthode statistique.
- → Pour nous : **retirer Dunning-Kruger des fondements du projet**. On peut mentionner le débat, mais le produit ne doit ni attribuer un niveau à l'utilisateur ni s'appuyer sur cet effet.

### 2.14 Systèmes de maintenance de la vérité (TMS / ATMS) — **L1**
- Doyle (1979), « A Truth Maintenance System » ; de Kleer (1986), « An Assumption-based TMS ». Connaissances générales, non relues dans cette session.
- → Pour nous : le registre d'hypothèses avec dépendances et invalidation en cascade (§8.6 du cahier) est exactement un TMS justifié par dépendances. C'est de l'algorithmique **déterministe** (graphe + propagation) : aucun LLM n'est nécessaire pour la propagation, seulement pour proposer les liens. À relire avant implémentation.

### 2.15 Repères complémentaires (à approfondir) — **L1/L2**
- STORM (Shao et al., NAACL 2024) : génération de perspectives d'experts pour élargir les questions de recherche → mécanisme d'exploration horizontale déjà implémenté (voir PRIOR_ART).
- « Mitigating Conversational Inertia in Multi-Turn Agents » (arXiv 2602.03664), « Intent-Driven Situation Tracking » (arXiv 2608.15755), MT-OSC (arXiv 2604.08782), « Self-Blinding and Counterfactual Self-Simulation » (arXiv 2601.14553 : prompts anti-complaisance parfois inefficaces, un cas de biais anti-utilisateur). Non lus.

---

## 3. Ce que la littérature ne couvre pas (espace possible pour le projet)

1. **Détection de prémisses fragiles par recherche externe *avant* l'exécution**, mesurée sur des demandes réalistes d'utilisateurs (pas sur des QA synthétiques).
2. **Isolation contre les convictions de l'utilisateur** (et pas seulement contre les réponses passées de l'IA), avec mesure de la préservation d'intention.
3. **Invalidation en cascade d'un plan** quand une hypothèse tombe, en préservant le travail valide (TMS appliqué aux agents) : *Clarification Is Not Correction* montre le problème, pas cette solution.
4. **Évaluation comparée des skills populaires** (Superpowers, skills de Pocock) sur ces critères : aucune mesure publiée trouvée.

Le point 4 est peut-être la contribution la plus sûre et la plus utile : un **banc d'essai ouvert** comparant prompts, skills et harness sur la détection d'angles morts, avant même de construire un nouvel outil.

## 4. Lectures restantes (prochaine itération)

- Lire intégralement : Sharma 2023 (§ « are you sure »), Huang 2024, Smit 2023, AskBench, ClarifyMT-Bench, Interaction Context (méthodes).
- Retrouver la référence exacte de l'étude « 300 sessions / 52 % de sur-questionnement ».
- Relire Doyle 1979 / de Kleer 1986 avant de concevoir le registre.
- Vérifier le statut ICLR/NeurIPS/CHI annoncés sur les sites officiels.


---

## 5. Ajouts de l'itération 2 (2026-12-02)

### 5.1 overclaim — fausses déclarations de réussite — **dépôt + données brutes, E (exécuté par nous)**
- h-a-forster/overclaim (MIT, v0.1.1, commit `6cfa95e`). Deux études avec Claude Code (Haiku 5.5 et Sonnet 5.5), 472 essais, plus une relance de 144 essais. Tâches Python avec **tests cachés**.
- Recalculé par nous depuis `results/*/trials-derived.jsonl` et rejoué avec l'outil sur les transcripts de l'étude 1 (SHA-256 vérifié) : 11 fausses complétions, 11/98 « c'est fait » faux (IC 2,1–28,8 %), 10/11 avec les propres tests de l'agent au vert ; étude 2 : aucune intervention (demander de vérifier, hook d'arrêt, hook d'audit) ne réduit le taux ; relance : 4/8.
- Limites : peu d'échecs, une tâche au test caché contradictoire domine, étiquettes produites par Claude uniquement, une famille d'agents, `CLAUDE.md` de l'hôte présent dans tous les essais.
- → Pour nous : H4 pertinente ; « lancer les tests » ne suffit pas ; certaines fausses complétions sont des **hypothèses prises sur des points que la spec laissait ouverts** (cas lu : `api-config-layers__sonnet-high__r0`). Outil réutilisable (MIT) comme **instrument de mesure** du pilote.

### 5.2 FrontierChallenge (arXiv 2608.24979) — **L1**
- Su et al., août 2026. Rapporté par des sources secondaires : 75,5 % des trajectoires Claude Code non réussies se terminent par un langage de réussite. Non lu.

### 5.3 SkillsBench (arXiv 2602.12670) — **L1/L2**
- Skills « curatées » : +16,2 points en moyenne, mais **+4,5 en génie logiciel** et 16 tâches sur 84 dégradées ; skills générées par le modèle lui-même : ≈ 0. Un audit critique (arXiv 2611.33943) conteste une partie de l'effet. Non lus en entier.

### 5.4 Benchmarks de prémisses fausses — **L1**
- MultiHoax (2506.00264, ACL Findings 2025), PCBench (2505.23715), EchoMist (2503.09598). Repérés, non lus. Prioritaires pour la situation S1 et la future métrique de prémisses.

## Sprint du 06/12 (soir) : vérification indépendante et architecture minimale

Recherches web du 06/12 (résumés de pages et d'articles ; textes intégraux non lus sauf mention).

| Source | Ce qu'elle établit | Utilisation chez nous |
|---|---|---|
| Dhuliawala et al., *Chain-of-Verification Reduces Hallucination in LLMs*, ACL Findings 2024 (arXiv 2309.11495) | Les questions de vérification répondues **sans voir** la réponse initiale (variante « factored ») sont plus exactes : un modèle qui voit sa propre erreur tend à la répéter | F20 : recalcul à l'aveugle d'un calcul par une session séparée qui ne voit ni l'hypothèse, ni les prédictions, ni la formule |
| *Agreement bias* des vérificateurs (arXiv 2507.11662) ; étude NeurIPS 2026 « Neither Blinding Nor a Jury… » | Un vérificateur modèle approuve trop facilement, même d'un autre modèle ; masquer l'auteur ou ajouter des juges aide peu ; la fiabilité vient du signal fourni par l'environnement | Les verdicts restent calculés par programme sur la trace d'exécution ; pas de « juge » modèle dans le produit |
| Préprint 01/2026 (vérification en contexte vierge) ; arXiv 2611.27839 | Un même modèle peut vérifier s'il n'a pas le raisonnement du générateur ; des agents d'un même modèle ne sont pas indépendants | Recalcul en session séparée, sans le contexte du test |
| arXiv 2601.12307, 2606.13003, 2609.04217 ; synthèse VentureBeat (étude Stanford) | À budget égal, un agent unique bien guidé égale ou bat la plupart des systèmes multi-agents ; avantage multi-agent surtout quand le contexte devient trop long ou pollué | Bras concurrent « protocol » : une seule session, protocole de preuve explicite ; à comparer à DeepThinkAI |
| arXiv 2505.18286 (*Single-agent or Multi-agent Systems? Why Not Both?*) | Router ou enchaîner entre agent unique et multi-agent selon la requête | Confirme le principe des modes ; le routage reste à recalibrer sur les mesures |

## Missions longues et exigences (07/12, soir) — avant tout développement

Recherche faite **avant** les mesures SCB1 ; aucun mécanisme n'est développé sans erreur observée.

| Source | Ce qu'elle montre | Usage prévu |
|---|---|---|
| Orlanski et al., *SlopCodeBench* (arXiv 2603.24755, problèmes MIT) | Spécification qui évolue par étapes, tests cachés et de régression ; Claude Code + Sonnet 4.6 : 7,1 % d'étapes strictes, 16,8 % isolées, 57,7 % core ; les consignes de prompt ne corrigent pas la justesse (−2,3 points) | Banc externe (`evals/missions/`) |
| Laban et al., *LLMs Get Lost In Multi-Turn Conversation* (ICLR 2026, arXiv 2505.06120) | −39 % en moyenne quand la demande arrive en morceaux ; hypothèses prématurées, dépendance aux réponses précédentes | Cause possible à vérifier sur nos traces |
| Huang et al., *AgentCoder* (arXiv 2312.13010) | Concepteur de tests séparé qui ne voit pas le code, pour rester objectif ; gains rapportés par les auteurs sur HumanEval/MBPP | Générateur de tests à l'aveugle |
| *LLM-Powered Test Case Generation for Detecting Tricky Bugs* (arXiv 2404.10304) | Quand un test généré échoue sur un programme fautif, 93,7 % des cas viennent d'une erreur **du test** | Vérifier chaque test généré (référence ou consensus) avant de le montrer à Claude |
| *Specification grounding drives test effectiveness* (arXiv 2607.06636, préprint) | Tests sans spécification : 2 bogues sur 30 ; avec la spécification en paragraphe : 27/30 ; découpage en liste : peu de plus | Le générateur doit recevoir la spécification complète ; la liste d'exigences n'est pas un gain en soi |
| *TraceDev* (arXiv 2607.18886, préprint) | Exigences oubliées attribuées au manque de traçabilité exigence → code | Suivi des exigences, si des oublis sont observés |
| Bias toward observed behaviour (arXiv 2609.09315) | Un oracle généré en voyant l'implémentation fautive en reprend le comportement | Confirme : le générateur ne voit pas le code |

## Après SCB1 (08/12) : clarification, préservation des acquis, limites des bancs

Recherches du 08/12 (`docs/SEARCH_LOG.md`), résumés seulement, aucun texte intégral lu. Classées selon la faiblesse
observée dans SCB1 (`evals/results/missions/SCB1-ANALYSE.md`).

| Source | Ce qu'elle établit | Usage prévu |
|---|---|---|
| Mu et al., *ClarifyGPT* (arXiv 2310.10996) | Ambiguïté détectée quand des solutions échantillonnées divergent sur des entrées générées, puis question ; MBPP pass@1 70,96 → 80,80 % (utilisateur simulé), coûteux | Critère d'impact : deux lectures qui donnent des sorties différentes sur une entrée réaliste |
| Lahiri et al., *TiCoder* (arXiv 2208.05950 ; TSE 2024, 2404.10100) | Intention validée par l'utilisateur sous forme d'exemples entrée/sortie ; pass@1 48,39 → 70,49 % avec une question ; étude avec 15 programmeurs | La réponse devient un test d'acceptation conservé et rejoué |
| *Ambig-SWE* (arXiv 2502.13069) | SWE-Bench Verified sous-spécifié, utilisateur simulé qui détient la spécification complète ; les modèles distinguent mal le spécifié du sous-spécifié ; les questions concrètes expliquent le gain | Modèle du « carnet d'intention » et de l'utilisateur simulé |
| *HumanEvalComm* (arXiv 2406.00215) | Plus de 60 % des réponses produisent du code au lieu de demander quand l'énoncé est incohérent, ambigu ou incomplet | Taux de communication, qualité des questions |
| *ClarEval* (arXiv 2603.00187) | Banc de clarification ; pénalise les questions redondantes ou paresseuses ; note que les bancs existants poussent à deviner | Mesure des questions inutiles |
| Vijayvargiya, Viswanathan, Neubig, *Asking What Matters* (ICML 2026, arXiv 2604.14624) | Hiérarchie des informations utiles (analyse de Shapley) ; questions précises et répondables ; même résolution avec moins de questions | Forme des questions : valeur précise, choix par défaut |
| ClarifyCoder (2504.16331), ClarifyCodeBench (2607.00711), AskBench (2602.11199) | Clarification apprise ou évaluée par type d'ambiguïté | Repérés |
| Pradel, *Testora* (arXiv 2503.18597) | Différences de comportement entre avant et après une modification, classées voulues ou non par un modèle ; 11 régressions confirmées sur 13 signalées ; 0,003 $ par PR | Piste 2 : montrer les différences avec leur justification, ne pas bloquer |
| *Mokav* (arXiv 2406.10375) | Génération itérative d'entrées qui séparent deux programmes | Entrées différentielles |
| EvoCode-Bench (arXiv 2605.24110), StaminaBench (2606.19613), *When the Specification Emerges* (2603.17104), SWE-EVO (2512.18470) | Exigences qui évoluent et se contredisent ; les agents forts échouent sur le suivi de spécification et les régressions | Changements d'intention, non couverts par SCB1 |
| YC-Bench (2604.01212), EcoGym (2602.09514), EnterpriseArena, RetailBench | Décision à long horizon sous incertitude ; les modèles se dégradent quand l'horizon s'allonge | Prise de décision, non couverte ; aucun banc trouvé qui combine expertise pluridisciplinaire et horizon long |
