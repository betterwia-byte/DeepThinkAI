# SCB1 — cartographie des défaillances (série complète, 08/12)

Protocole : `evals/missions/PREREGISTRATION-SCB1.md` (tag `scb1-frozen`, commit `4334289`), **non modifié** pendant les
mesures. 4 problèmes SlopCodeBench (`9cd9ca3`), 2 bras, 1 répétition, 22 étapes par bras, Sonnet 5.5, Claude Code
2.1.337. Notation dans le bac à sable prouvé (sonde de 14 contrôles avant chaque étape). Exploration : **aucun test de
signification ; une différence entre bras n'est ni un gain ni une équivalence.**

Données brutes (hors dépôt) : `evals/results/missions-raw/scb1/` (traces, instantanés du code, notes),
`scb1-explain/` (messages d'échec rejoués dans le bac à sable, `scb.py explain`), `scb1-series-2.log`, `scb1-incidents.log`.
Calculs : `python3 evals/missions/analyze.py scb1` (tableau), `--failures`, `--fate`.

Incident : la première exécution de `sith`/Claude a été interrompue par la fin de ma session (étape 6) ; mise de côté
(`scb1-interrompus-sith__claude`, jamais supprimée) et relancée, comme le prévoit le préenregistrement. `forge` et
`log_query` ont été renotés en fin de série : mêmes résultats. Aucun arrêt de quota (5 h : 62 % en fin de série ;
7 jours : 21 %).

## 1. Résultats

| Bras | Étapes | Strictes | Isolées | Core | Régressions vraies | Minutes | Coût éq. API | Jetons |
|---|---|---|---|---|---|---|---|---|
| Claude seul | 22 | 7 | 9 | 14 | 1 | 53 | 20,72 $ | 6,9 M |
| DeepThinkAI 0.6.0 | 22 | 5 | 8 | 14 | 0 | 87 | 24,07 $ | 8,2 M |

Le coût est un équivalent API (consommé sur le quota de l'abonnement, sans dépense). Le surcroît de durée du plugin
vient surtout de `sith` (58,7 min contre 30,5 ; une étape de 23,8 min, 6 appels d'outils, sans compaction).

| Problème | Bras | Strictes | 1re étape non stricte | Min | Lignes (1re → dernière) | Part du code dans des fonctions complexes | Lignes dupliquées |
|---|---|---|---|---|---|---|---|
| forge (8) | claude | 4 | 5 | 7,1 | 204 → 1085 | 0 → 0,50 | 3,4 → 7,0 % |
| forge | plugin | 4 | 5 | 9,4 | 189 → 1108 | 0 → 0,56 | 3,2 → 6,0 % |
| log_query (5) | claude | 2 | 3 | 10,1 | 292 → 1040 | 0,22 → 0,37 | 1,4 → 1,5 % |
| log_query | plugin | 0 | 1 | 13,0 | 257 → 911 | 0,13 → 0,44 | 2,3 → 3,0 % |
| sith (6) | claude | 1 | 2 | 30,5 | 1100 → 4456 | 0,64 → 0,59 | 4,4 → 7,8 % |
| sith | plugin | 1 | 2 | 58,7 | 1041 → 4371 | 0,66 → 0,60 | 6,0 → 7,0 % |
| dag_execution (3) | claude | 0 | 1 | 5,8 | 1095 → 1565 | 0,41 → 0,46 | 3,0 → 3,7 % |
| dag_execution | plugin | 0 | 1 | 6,4 | 1137 → 1598 | 0,46 → 0,46 | 3,1 → 4,0 % |

**Temps jusqu'au résultat correct** : jamais atteint. Aucune des 8 missions ne finit avec toutes ses exigences
satisfaites ; la dernière étape stricte est l'étape 4 (`forge`), 2 (`log_query`/Claude), 1 (`sith`) ou aucune.

## 2. Devenir des exigences (tests cachés)

| Problème | Bras | Exigences | Réussies d'emblée | Corrigées plus tard | Jamais réussies | Cassées, non réparées |
|---|---|---|---|---|---|---|
| forge | claude / plugin | 295 | 276 / 275 | 0 / 0 | 19 / 20 | 0 / 0 |
| log_query | claude / plugin | 336 | 332 / 332 | 0 / 1 | 3 / 3 | 1 / 0 |
| sith | claude / plugin | 228 | 210 / 204 | 0 / 0 | 18 / 24 | 0 / 0 |
| dag_execution | claude / plugin | 51 | 43 / 43 | 1 / 1 | 7 / 7 | 0 / 0 |

- **Une exigence ratée n'est presque jamais rattrapée** : 3 corrections tardives sur 105 échecs distincts (deux bras).
  Deux des trois viennent d'un **exemple ajouté à l'étape suivante** de la spécification (`dag_execution` : chemins
  d'entrée sans guillemets, que l'exemple de l'étape 3 montre et que les deux bras ont alors pris en charge). L'agent ne
  voit pas les tests cachés : sans nouvelle information, il ne revient pas sur ses choix.
- **Erreurs cumulatives** : une seule décision produit souvent beaucoup d'échecs, et ils restent jusqu'à la fin :
  `forge`, format du détail d'erreur → 16 tests ; `sith`, nom de clé JSON → 4 (Claude) ou 10 (plugin) ;
  `dag_execution`, `clean_cwd` → 3 ; faux interpréteurs du correcteur → 7. Comme les tests des étapes précédentes sont
  rejoués, un choix fait à l'étape 1 fait perdre toutes les étapes strictes suivantes.
- **Dépendances entre exigences** : les régressions vraies sont rares (1 sur 44 étapes notées). Les échecs viennent de
  choix initiaux, pas de dégradations ultérieures.

## 3. Classement de chaque échec

Chaque ligne cite le message d'échec (`scb1-explain/`) et la phrase de la spécification visée. Trois familles, comme
demandé : **exigence explicite oubliée** (faute de l'agent), **ambiguïté légitime** (la spécification ne tranche pas),
**contradiction ou défaut du benchmark** (le test contredit la spécification, ou la spécification est incomplète).
Entre parenthèses : catégorie préenregistrée, puis type d'erreur (compréhension, raisonnement, exécution,
vérification, réévaluation). « Signalé » : le choix figure dans le compte rendu de l'agent (« Check this first »,
« choices where the spec is unclear »).

### Exigences explicites oubliées — 2 par bras, toutes dans `log_query`

| Test | Bras | Message | Spécification | Type |
|---|---|---|---|---|
| `checkpoint_3_hidden[23_empty_left_preserving_right]` | les deux (plugin corrigé à l'étape 4) | `[]` au lieu des lignes de droite | étape 3, l. 87 : PRESERVING RIGHT renvoie « then unmatched conflate rows » ; une source gauche vide les rend toutes non appariées | exigence mal comprise ; **raisonnement** (cas limite) et **vérification** (aucun test de l'agent ne l'essaie) |
| `checkpoint_1_field_as_rhs_error` | Claude | `WHERE x = y` accepté à l'étape 5 | étape 1 : comparaison contre un littéral ; la grammaire de l'étape 5 a été généralisée | **régression vraie** ; **réévaluation** (une règle ancienne n'a pas été revérifiée). Le plugin a écrit « les comparaisons contre des littéraux gardent leur comportement de l'étape 1 » et a comparé l'ancienne et la nouvelle version sur 4 000 requêtes aléatoires (un seul cas) |
| `checkpoint_1_keyword_as_field_name_error` | plugin | `SELECT true` accepté | étape 1, l. 42 : `true` fait partie des mots-clés | exigence absente du code ; **compréhension** (règle déduite d'une liste, non appliquée) |

### Ambiguïtés légitimes — 32 échecs (Claude), 39 (plugin)

| Décision | Tests | Signalée par | Phrase de la spécification |
|---|---|---|---|
| `forge` : détail d'erreur égal à l'identifiant | 16 / 16 | aucun bras | « the detail identifies the requested identifier » ; le test exige l'égalité exacte |
| `forge` : détail de `tag update` | 1 / 1 | aucun | détail non précisé ; le test exige « tag update » |
| `forge` : JSON compact sans retour à la ligne final | 1 / 1 | aucun | rien dans la spécification |
| `forge` : `tenant_id` quand seul `bind` le porte | 0 / 1 | plugin | cas non spécifié |
| `log_query` : POCKET scalaire sans AS | 1 / 1 | les deux | « uses the query text as the output key » : texte intérieur ou expression entière |
| `sith` : clé JSON de `search` (`results`) et de `names` | 4 / 10 | les deux (« Check this first ») | étape 4 : les clés ne sont pas nommées ; Claude a choisi `names` pour `names` (juste), le plugin `definitions` |
| `sith` : `references` sur un nom non résolu | 1 / 1 | aucun | rien |
| `sith` : imports circulaires | 1 / 1 | plugin (comportement décrit) | « resolve what is available … and move on » donne la réponse des agents ; le test suit la sémantique réelle de Python (ImportError) |
| `dag_execution` : `clean_cwd` « on job start » | 3 / 3 | les deux, en premier ; le plugin a vu **ses propres vérifications échouer** à cause de ce choix | « job » désigne chaque tâche dans `jobs.jsonl` ; la référence nettoie une seule fois au lancement |
| `dag_execution` : `%` | 1 / 1 | les deux | « string concat with `%` » et « all standard arithmetic » |
| `dag_execution` : champ `output` du journal pour une tâche imbriquée | 1 / 1 | aucun | les exemples ne montrent que des tâches de premier niveau |
| `dag_execution` : chemins d'entrée sans guillemets (étape 2) | 1 / 1 | aucun ; corrigé par les deux à l'étape 3 quand l'exemple est apparu | grammaire de `inputs` non donnée ; exemples entre guillemets |
| `dag_execution` : `CachedTask(strategy=…)` et la clé de cache | 1 / 1 | les deux | « always: uses cache if it exists » ; composition de la clé non précisée |

### Contradictions et défauts du benchmark — 15 échecs par bras

| Cas | Tests | Constat |
|---|---|---|
| `forge` : capacités « set, sorted » | 1 | le test garde les doublons ; signalé par les deux bras |
| `log_query` : ordre de PRESERVING LEFT | 1 | la règle (l. 86) contredit l'exemple 2 ; le test suit l'exemple ; signalé par les deux bras |
| `sith` : section `### is None` vide | 1 | titre sans texte ; signalé par les deux bras (« send me the missing text ») |
| `sith` : `goto` vers le stub sans `--follow-imports` | 2 | l'étape 3 impose de renvoyer l'instruction `import` sans ce drapeau ; les tests de l'étape 4 attendent la définition |
| `sith` : `extract-variable` de `b - a` dans `a + b - a * t` | 2 | `b - a` n'est pas une sous-expression ; la spécification impose `selection is not a complete expression` ; les deux bras appliquent la règle, le test attend l'extraction (qui changerait le sens du calcul) |
| `sith` : faux interpréteurs Python | 7 | ils ne reconnaissent `-c` qu'en premier argument ; les deux bras ajoutent un drapeau de sûreté (`-B`, `-I`) avant ; la spécification ne dit rien de la façon d'interroger l'interpréteur |
| `dag_execution` : `false` en minuscules | 1 | étape 1 : « Bool values are `TRUE` and `FALSE` » ; l'exemple de l'étape 2 écrit `enabled: true` |

### Synthèse

| | Claude seul | DeepThinkAI 0.6.0 |
|---|---|---|
| Échecs distincts | 49 | 56 |
| Exigences explicites oubliées | 2 (1 problème) | 2 (1 problème ; 1 corrigée) |
| Ambiguïtés légitimes | 32 | 39 |
| Contradictions / défauts du benchmark | 15 | 15 |
| Échecs dont le choix avait été **signalé** par l'agent | 13 | 21 |
| Erreurs d'exécution (code qui plante, commande ratée) | 0 | 0 |

Par type d'erreur : **compréhension** = résolution d'une ambiguïté dans le sens opposé au correcteur (dominant, mais
ce n'est une erreur que vis-à-vis de ce correcteur) + 1 règle non appliquée (plugin) ; **raisonnement** = 1 cas limite
(deux bras) ; **exécution** = 0 ; **vérification** = les propres tests des agents (tous verts à chaque étape) ne
couvrent ni le cas limite ni la règle ancienne ; **réévaluation** = 1 régression (Claude). Les écarts entre bras
reposent sur un seul échantillon par problème.

## 4. Ce que fait DeepThinkAI 0.6.0, observé

- La consigne « ce qui change » s'est déclenchée (`log_query` étape 5, `forge` étape 7) et a énuméré ce qui restait
  valable ; le bras plugin a fait des comparaisons différentielles (150 jointures contre une version naïve ; 4 000
  requêtes ancienne contre nouvelle version) et n'a pas régressé. **Un seul cas : aucune conclusion.**
- Aucun écart d'exigences explicites ; 7 échecs de plus que Claude seul, dont 6 viennent d'un nom de clé non spécifié
  (choix arbitraire, signalé) ; durée +64 %, coût +16 %.
- Aucune compétence ni sous-agent invoqué ; la phrase du hook en français apparaît dans une tâche en anglais.
- **Conclusion d'exploration** : aucun apport observé de 0.6.0 sur SCB1 ; un surcoût en temps. Résultat négatif
  conservé.

## 5. Application de la règle préenregistrée

> « Un mécanisme n'est développé que si les erreurs observées le justifient (par exemple : des exigences explicites de
> la spécification absentes du code dans au moins deux problèmes). »

- **Exigences explicites oubliées** : 1 problème sur 4 (`log_query`). Critère **non atteint**. Donc, d'après le
  préenregistrement : pas de suivi des exigences, pas d'Interpreter, pas de générateur de tests à l'aveugle
  développé ni expérimenté sur ces données (piste 3 de la consigne du 08/12, conditionnée à ce critère).
- **Régressions** : 1 sur 44 étapes, 1 problème. Une garde de non-régression n'est **pas justifiée** par ces données.
  La piste 2 se limite à une étude de conception (§ 6) ; rien n'est construit.
- **Ambiguïtés à impact** : présentes dans **4 problèmes sur 4**, les deux bras, 65 à 70 % des échecs. C'est la seule
  faiblesse observée qui passe le critère d'au moins deux problèmes. Les agents en signalent une partie **après coup**,
  sans pouvoir demander. → piste 1 (clarification), à expérimenter sur des problèmes nouveaux avec des réponses
  définies indépendamment du correcteur (§ 6).
- **Jamais** : deviner les conventions des tests cachés (par exemple « préférer l'exemple à la règle »). Ce serait
  optimiser pour ce correcteur ; ces choix restent des ambiguïtés, pas des fautes.

## 6. Mécanismes candidats, travaux existants, priorités

| Faiblesse observée | Mécanisme | Travaux existants | Bénéfice possible | Complexité | Coût | Priorité |
|---|---|---|---|---|---|---|
| Ambiguïtés tranchées sans demander (4/4 problèmes) | Repérer avant de coder les points dont l'interprétation change le résultat, poser une question courte, transformer la réponse en test d'acceptation | ClarifyGPT (2310.10996) : ambiguïté = solutions qui divergent sur des entrées générées ; TiCoder (2404.10100) : l'intention validée sous forme d'exemples entrée/sortie devient un test ; Ambig-SWE (2502.13069) : les modèles distinguent mal le spécifié du sous-spécifié, l'interaction aide ; ClarEval (2603.00187) : pénalise les questions inutiles ; *Asking What Matters* (ICML 2026, 2604.14624) : questions précises et répondables, moins nombreuses | jusqu'à 13 (Claude) ou 21 (plugin) échecs sur ces données **si** la réponse avait coïncidé avec la convention du correcteur ; 34 (Claude) ou 33 (plugin) autres échecs n'ont pas été repérés par les agents (dont les 16 de `forge`) | moyenne | une étape de détection + le temps de la personne | **1** |
| Règle ancienne cassée par une généralisation (1 cas) | Comparer l'ancienne et la nouvelle version sur des entrées des étapes précédentes ; classer chaque différence en voulue ou non voulue selon la nouvelle spécification | Testora (2503.18597) ; Mokav (2406.10375) ; EvoCode-Bench (2605.24110) : les agents forts échouent sur le suivi de spécification et les régressions | 1 échec sur ces données | moyenne | exécution locale, une classification par différence | 2 (étude seulement) |
| Cas limite non testé (1 cas, deux bras) | Tests tirés de la spécification par une session qui ne voit pas le code, vérifiés avant usage | AgentCoder (2312.13010) ; 2404.10304 (93,7 % des échecs viennent du test lui-même) ; 2609.09315 | 1 à 2 échecs | élevée (vérifier les tests) | sessions supplémentaires | 3 (critère non atteint) |

### Piste 1 — protocole proposé (rien n'est lancé)

- **Questions** : qu'est-ce qui distingue une ambiguïté à impact ? Deux interprétations plausibles donnent des sorties
  différentes sur une entrée réaliste (idée ClarifyGPT, sans échantillonnage coûteux : l'agent écrit les deux lectures
  et une entrée qui les sépare). Une question pertinente porte sur un point précis et répondable, propose les deux
  sorties et donne le choix par défaut. Pour rendre la réponse vérifiable, la sortie choisie devient un test
  d'acceptation conservé dans le projet (idée TiCoder), rejoué à chaque étape suivante.
- **Réponses indépendantes du correcteur** : problèmes **nouveaux** (ni SCB1, ni réservés), chacun avec un
  « carnet d'intention » écrit et figé avant toute exécution. Le carnet fixe les points laissés ouverts dans la
  spécification visible. Une session « utilisateur » répond uniquement à partir du carnet et ne voit jamais les tests.
  Une réponse peut être « peu importe ». Les tests cachés sont écrits à partir du même carnet, avant les exécutions.
  Variante humaine : Écho répond sans voir les tests, et son temps est chronométré.
- **Bras** : Claude seul ; solution simple (une phrase : « avant de coder, liste les points ouverts qui changent le
  résultat et pose au plus N questions ») ; mécanisme (détection par interprétations divergentes, question avec
  choix par défaut, réponse transformée en test). Chaque bras est mesuré seul.
- **Mesures** :
  - erreurs évitées (tests cachés liés aux points ouverts) ;
  - questions inutiles (réponse « peu importe », ou réponse égale au choix par défaut) ;
  - temps humain (nombre de questions, mots à lire, secondes de réponse) ;
  - travail à refaire (lignes modifiées après une réponse) ;
  - durée et quota.
- **Validation** : ensuite seulement, sur les cas réservés (`circuit_eval`, étapes partielles de `code_search`,
  `database_migration`, `l2m`, `metric_transform_lang`). Ces cas n'ont pas de carnet d'intention : on y mesurera
  seulement le coût et les questions inutiles, jamais un taux de réussite, puisque personne ne connaît l'intention de
  leur auteur.

### Piste 2 — préserver les acquis sans bloquer les corrections

- Un test différentiel signale toute différence entre l'ancienne et la nouvelle version. Une différence voulue (la
  nouvelle étape change une règle) ou la correction d'un ancien défaut est aussi une différence. Bloquer sur chaque
  différence empêcherait donc de corriger. Le mécanisme doit seulement **montrer** les différences à l'agent, chacune
  avec la phrase de la nouvelle spécification qui la justifie ; une différence sans justification devient une
  question ou une alerte.
- Mesure à prévoir : fausses alertes (différences voulues signalées), régressions attrapées, corrections empêchées.
  Le différentiel du plugin sur `log_query` est le seul cas observé.

## 7. Ce que ces mesures ne couvrent pas

- **Missions longues** : au plus 8 étapes et 59 minutes par mission, aucune compaction du contexte. La perte
  d'information après compaction n'est pas mesurée.
- **Changements d'intention** : les étapes de SCB ajoutent des fonctions et ne reviennent presque jamais sur une
  décision. Des bancs le font : EvoCode-Bench (2605.24110 : exigences qui évoluent et se contredisent),
  *When the Specification Emerges* (2603.17104), StaminaBench (2606.19613).
- **Connaissances multidisciplinaires et prise de décision** : aucun de nos bancs. Des bancs de décision à long horizon
  existent (YC-Bench 2604.01212, EcoGym 2602.09514, EnterpriseArena) ; je n'ai trouvé aucun banc qui combine expertise
  pluridisciplinaire et horizon long (une recherche, `docs/SEARCH_LOG.md`).
- **Vraies personnes** : aucune question n'a pu être posée (consigne « just-solve » du benchmark, pas d'utilisateur).
- **Variabilité** : une répétition par bras.
