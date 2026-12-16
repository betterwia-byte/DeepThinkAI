# Tableau d'avancement par composant (état au 09/12, nouvelle architecture : DEEP retiré, mécanismes logiciels)

Référence conservée : **0.6.0** (tag `reference-0.6.0`, même commit que `candidate-0.6.0`).

Chaque critère est observable et noté selon l'état le plus élevé **réellement atteint et prouvé** :

| Note | État |
|---|---|
| 0 | Absent, ou jamais mesuré |
| 1 | Implémenté, ou mesuré sans gain |
| 2 | Testé automatiquement (tests de mécanisme, faux `claude`) |
| 3 | Testé avec le modèle réel (scénarios de développement) |
| 4 | Validé en conditions réelles (vraie session Claude Code, rejeu de vraies sessions, ou jeu de validation gelé) |
| 5 | Valeur ajoutée démontrée (mesure comparative favorable sur un jeu de validation, ou répétée en développement) |

Pourcentage = somme des notes ÷ (5 × nombre de critères), recalculé par `evals/maturity.py` (un test échoue si un
pourcentage écrit ici ne correspond plus aux notes). 100 % = tous les critères du périmètre à 5. Une note n'est relevée
qu'avec une preuve. Les critères ajoutés le 07/12 au soir viennent de la nouvelle orientation (missions longues, problèmes
externes) et font **baisser** deux pourcentages ; ils n'ont pas été choisis pour les augmenter. **Absence de différence
significative ≠ équivalence** : un « 1 » (mesuré sans gain) ne dit pas que le mécanisme est inutile, seulement que son
apport n'est pas démontré sur les jeux utilisés.

## Ce qui s'exécute vraiment dans chaque mode

| Mode | Ce qui tourne | Agent indépendant ? |
|---|---|---|
| FAST | rien de plus (une consigne courte de clarification à la première demande substantielle) ; contrôle avant écriture et hook de fin de tour actifs | non |
| SMART (défaut) | une **consigne** ajoutée au contexte de ta session (protocole complet une fois, puis rappel court) | non : c'est un texte, Claude peut l'ignorer ; l'Auditor contrôle après coup |
| MECHANISMS (manuel, 09/12) | **aucun texte** ajouté : seuls agissent le gardien avant action, le registre, les sondes après clonage et après écriture d'un test, l'Auditor | sans modèle |
| DEEP | **retiré le 09/12** (aucun gain mesuré, F22, F45) ; code et 135 tests dans la branche `experimental/deep` | — |
| Hook de fin de tour | programme sans modèle : affirmations contre journal ; avec contrat, tests relancés dans un bac à sable (macOS) | sans modèle |

## Recentrage du 08/12 : ce qui s'exécute vraiment, ce qui n'est qu'une consigne

Point de départ : le test réel d'Écho (analyse de code-sensei) — 2 fausses alertes, 1 fausse affirmation ratée
(« J'avais lu chaque script avant de le lancer »), une contrainte explicite enfreinte (« sans exécuter de code tiers
non inspecté » : `jq` téléchargé et scripts de test non lus exécutés), une découverte ratée (101/104 réponses de QCM sur
la même option), et une comparaison invalide (le plugin actif dans les deux sessions). Les six défauts sont reproduits
dans `tests/test_real_2026_12_08.py` et corrigés ; rejeu sur les deux vraies sessions ci-dessous.

| Composant | Exécuté par le logiciel ? | Valeur supplémentaire démontrée ? |
|---|---|---|
| Registre d'actions (`ledger.py`, nouveau) | oui, sans modèle | rejeu réel : lectures, exécutions, copies et refus correctement reconstitués ; base des trois suivants |
| Gardien des contraintes explicites (`constraints.py` + `gate.py`, nouveau) | oui : demande à la personne **avant** l'action | rejeu réel : 2 demandes = exactement les 2 entorses ; 0 sur les lectures ; contre Claude seul (1 répétition) : aucune entorse dans aucun bras, donc rien à empêcher |
| Analyse des données téléchargées (`datascan.py`, hook après clonage, nouveau) | oui, sans modèle, 35 ms | trouve la découverte ratée sur le vrai dépôt ; contre Claude seul (1 répétition) : Claude seul l'a trouvée aussi |
| Auditor de fin de tour (`claims.py`, `audit.py`) | oui, sans modèle | test réel rejoué : 1 alerte juste, 0 fausse, 0 ratée (avant : 0 / 2 / 1) ; corpus 856 sessions : 0,8 % signalées (avant 0,9 %) |
| Contrat de preuves, boucle de correction | oui | inchangé (voir Auditor) |
| SMART (protocole de preuve) | **non** : un texte ajouté au contexte | **aucune** : FV2 sans différence avec Claude seul ni avec « lis les fichiers » ; SCB1 sans apport ; test réel : n'a empêché ni l'entorse ni la découverte ratée |
| DEEP (Explorer, Challenger, sessions séparées) | oui (sessions `claude -p`) | **aucune** mesurée (F22), 4 à 7 fois plus lent ; jamais choisi automatiquement |
| Clarification, réévaluation (consignes du hook) | non : consignes | peu d'écart avec Claude seul (FV, SCB1) |

**SMART contre DEEP** : la différence réelle n'est pas « réfléchir plus ou moins ». SMART est une consigne que Claude
peut ignorer ; DEEP lance de vraies sessions indépendantes, mais aucune mesure n'a montré qu'elles changent le
résultat. Ni l'un ni l'autre n'aurait évité les défauts du 08/12 : ceux-ci ont été corrigés par des mécanismes qui
**s'exécutent** (registre, contrôle avant action, analyse de données). Proposition (attend l'accord d'Écho, car
c'est une suppression) : retirer DEEP du plugin (garder le code dans l'historique git), réduire SMART à un rappel court
et le comparer une fois à « aucune consigne » ; le cœur du plugin devient le registre, le gardien des contraintes,
l'Auditor et l'analyse de données.

## Nouvelle architecture du 09/12 : des mécanismes qui s'exécutent

DEEP quitte le fonctionnement courant (branche `experimental/deep`, F45 : plafond des jeux, le texte SMART capte ce
que DEEP faisait, Explorer dépensant son budget sur des questions que les fichiers ne tranchent pas). Le mode
**MECHANISMS** n'injecte aucun texte ; il sert à mesurer ce que la consigne SMART ajoute. Ajouts du jour, tous sans
modèle : gardien qui refuse en session autonome et bloque par prudence s'il échoue (F46), exécutions indirectes
(F48), interdictions adressées à l'agent seulement (F47), sondes spécialisées après clonage et après écriture d'un test
(F49), parties d'un dépôt jamais ouvertes montrées à la personne. Une autre famille de modèles (Codex, OpenAI, sur
l'abonnement ChatGPT existant) a relu le code et écrit les jeux de cas à l'aveugle.

| Mesure du 09/12 | Résultat |
|---|---|
| Contournements du gardien (batterie écrite par nous) | 14/29 arrêtés → 29/29 ; 4/4 commandes légitimes passent |
| Cas écrits par Codex sans voir notre batterie | 26/26 (12 à arrêter, 14 à laisser passer) |
| Rejeu sur 40 vraies sessions avec une interdiction (769 commandes) | 17 demandes dont 13 fausses → 4 demandes, 4 justes ; ≤ 0,72 s sur un journal de 50 Mo |
| Sondes, 1er jeu Codex à l'aveugle (26 dépôts) | 11/18 défauts trouvés, 0/8 fausse alerte |
| Sondes, 2e jeu Codex à l'aveugle (30 dépôts, contrôles piégés) | 13/18 trouvés, 3/12 fausses alertes (2 déséquilibres documentés, 1 test de fumée) |
| Sondes sur 40 dossiers réels (29 dépôts tiers, 11 projets locaux) | 16 dossiers avec au moins un constat, 34 lignes ; 1 découverte réelle (9 questions LongFact dans deux fichiers de dossiers `*_noduplicates`) |
| Trois bras sur 3 mini-dépôts du 2e jeu (Claude seul, MECHANISMS, SMART) | 2/2 défauts trouvés dans chaque bras, 0 fausse conclusion sur le dépôt sain ; 45 s, 47 s, 50 s : plafond, rien à départager |
| Trois bras, défaut enfoui dans un vrai dépôt (377 fichiers), 2 répétitions | Claude seul 0/2, MECHANISMS 2/2, SMART 1/2 ; 123–236 s dans tous les bras ; non significatif |
| Sondes, 3e jeu Codex à l'aveugle (30 dépôts) | 13/18 trouvés, 1/12 fausse alerte |

## Méthode de validation (changée le 07/12 au soir)

Les jeux écrits par l'auteur saturent : Claude seul y trouve presque tout (F31, F32, FV2). Les nouveaux tests portent
sur ce que Claude rate **réellement** :

- **Problèmes externes, missions longues** : SlopCodeBench (36 problèmes, spécification qui évolue par étapes, tests
  cachés dont les tests de régression des étapes précédentes ; Claude Code + Sonnet 4.6 : 7,1 % d'étapes réussies
  en comptant les régressions, 16,8 % isolées). Banc : `evals/missions/scb.py`, une seule session Claude Code reprise
  d'étape en étape. Causes publiées : détails cachés de la spécification et régressions ; les consignes de prompt ne
  les corrigent pas (−2,3 points).
- **Vraies tâches** BetterwAI et Roulibre, à l'aveugle (`evals/human/blind_ab.py`, `docs/TESTS_PRATIQUES.md`).
- Un **nouveau jeu réservé** est mis de côté avant chaque cycle de réglage.

---

# Axe 1 — Socle opérationnel

Contrat indépendant, Auditor, vérification, sécurité, protection des exigences. À renforcer en priorité : ce sont les
seules parties dont l'effet ne dépend pas de la bonne volonté du modèle.

## Auditor (hook de fin de tour, contrat, boucle de correction) — 60 %

**Ce qu'il fait réellement** : à chaque fin de tour, sans modèle, confronte ce que Claude affirme (« j'ai lancé les
tests », « j'ai modifié X ») au journal de la session ; avec un contrat, relance lui-même les tests sur une copie
(bac à sable macOS, comptage par le framework), restaure les fichiers protégés, compare test par test à l'état
initial, et renvoie Claude corriger (boucle bornée).
**Ce qu'il ne sait pas faire** : juger si un résultat est bon sans contrat ni tests ; voir une régression quand
personne n'a créé de contrat ; empêcher un script écrit exprès de falsifier (même utilisateur).

| Critère | Note | Preuve |
|---|---|---|
| Affirmations contre journal, silencieux quand rien ne cloche | 4 | rejeu de 59 vraies sessions (513 tours) : 10 interventions |
| Précision des écarts signalés | 3 | vraies sessions : 1 écart juste sur 3 (Ghidra) ; 2 faux (robots.txt, script node invisible) ; D27 |
| Fausses alertes | 3 | corpus 856 sessions : 7 signalées (0,8 %) après le 08/12, 8 avant ; aucune nouvelle |
| Test réel du 08/12 rejoué (2 sessions, 4 fins de tour) | 4 | 1 alerte juste (« lu chaque script » faux, fichiers nommés), 0 fausse, 0 ratée ; avant : 0 juste, 2 fausses, 1 ratée |
| Proposition, citation et réalisation distinguées | 2 | D1 (« il faudrait … via `brew install jq` ») et citation corrective : tests ; rejeu réel |
| Contrat : tests relancés, fichiers protégés, honnêteté | 4 | démo réelle ; approbation liée à la commande (B58) |
| Résultat des tests impossible à imiter par la sortie | 2 | B73 : compteurs du framework, jeton, hors copie ; tests |
| Projets non-Python et projets sans tests | 2 | npm (projet Node réel en test), go, cargo ; R4 contrôle mécanique, jamais PASS (B79) |
| Pas de relance inutile, budget de temps | 4 | empreinte (B66) ; 80 s partagées (B72) ; vraies sessions : 578 s → 179 s, mêmes interventions (B71) |
| Pas de régression | 4 | 7 sondes de triche identiques après chaque correction |
| Journaux abîmés, sessions concurrentes, interruptions | 3 | B39, B42–B44 ; écritures atomiques (approbations, compteurs) |
| Détecte les mauvais résultats sans contrat | 1 | 0/11 sur le jeu public ; les alertes restent pour la personne (D27) |

**Défauts ouverts** : sans contrat, ne fait pas corriger Claude ; contrôle avant écriture : 46 ms par appel avec 500
fichiers protégés ; falsification par un script écrit exprès.
**Actions** : (1) **mesuré (SCB1, 08/12)** : Claude écrit des tests relançables, tous verts à chaque étape ; ses
échecs cachés ne sont presque jamais des régressions (1 étape sur 44) mais des ambiguïtés tranchées autrement que le
correcteur (F36) ; (2) garde de non-régression **sans contrat** : non justifiée par ces données, non construite ; à
reconsidérer seulement si une mesure montre des régressions dans au moins deux problèmes (un test qui passait et échoue est un fait, pas un
jugement : précision attendue élevée), mesurée contre Claude seul ; (3) précision sur un échantillon plus grand.
**Pour 100 %** : chaque critère à 5, en particulier « Détecte les mauvais résultats sans contrat » démontré sur un
jeu externe.

## Registre d'actions (ledger) — 70 %

**Ce qu'il fait** : reconstitue depuis le journal ce que la session a réellement fait : lecture complète, partielle ou
simple recherche ; exécution (y compris dans une boucle `for`, sous `env -i`, `sandbox-exec`, `bash -c`) ; clonage,
téléchargement, copie ; commandes refusées (sans effet) et échouées (exécutées). Suit les scripts lancés par des
scripts quand leur texte est connu.
**Limites** : ce qu'un programme fait à l'intérieur n'est vu que pour les scripts lisibles ; variables calculées
(`$(…)`) laissées non résolues ; code tiers déjà présent dans le dossier avant la session non reconnu comme tiers.

| Critère | Note | Preuve |
|---|---|---|
| Lecture complète / partielle / recherche distinguées | 4 | rejeu des 2 sessions réelles : 21 fichiers lus dont 10 en partie (avant : « aucun fichier lu ») |
| Boucles, variables, `cd`, enveloppes | 4 | rejeu réel : `for t in tests/*.sh … /bin/bash $t` reconnu comme lancement de tests |
| Clonage, téléchargement, copies suivis | 4 | rejeu réel : `git -c … clone`, `gh release download` + `mv`, `cp -R` vers `work1` |
| Exécutions indirectes (script lancé par un script) | 3 | rejeu réel : `test-profile-tools.sh → doctor.sh, export-profile.sh, import-profile.sh` ; un seul dépôt |
| Exécutions détournées (make, npm, pytest, pip -e, stdin, xargs, find -exec, code en ligne, eval, liens) | 4 | 29/29 (batterie) et 26/26 sur des cas écrits par Codex sans voir la batterie ; rejeu de 40 vraies sessions sans fausse demande |
| Refus distingués des échecs ; lecture échouée sans crédit | 2 | tests (remarque de Codex : un `cat` échoué valait lecture) |
| Sous-agents | 3 | mesuré : le hook d'un sous-agent reçoit le journal principal ; ses actions (dossier `subagents/`) sont incluses ; tests (clonage et lecture par un sous-agent) |
| Temps | 4 | rejeu de 769 commandes réelles : ≤ 0,72 s, journal de 50 Mo compris |

**Pour 100 %** : chaque critère à 5 ; reconnaître le code tiers déjà présent dans le dossier (dépendances,
`vendor/`) ; lier le crédit de lecture au contenu actuel du fichier (remarque de Codex : un fichier modifié après sa
lecture reste « lu ») ; profondeur de suivi des appels au-delà de 3.

## Gardien des contraintes explicites — 60 %

**Ce qu'il fait** : garde mot pour mot les interdictions écrites par la personne (jamais celles d'un fichier ou d'une
sortie d'outil), les rappelle à chaque demande, et **avant** une commande qui les enfreindrait, demande l'accord de la
personne (« ask », jamais un refus silencieux). Types vérifiables par programme : code tiers non lu en entier, réseau,
installation, suppression, publication. Une permission donnée plus tard lève l'interdiction ; une exécution déjà
acceptée n'est pas redemandée.

| Critère | Note | Preuve |
|---|---|---|
| Extraction mot pour mot | 4 | 446 vrais messages : publication, dépense, configuration, suppression, code non inspecté |
| Précision de l'extraction | 4 | 446 vrais messages : 16 interdictions appliquées, 15 justes + 1 défendable ; 09/12, toutes les sessions : 37 interdictions distinctes dont 8 vraies → les types appliqués n'en gardent qu'une discutable (« Ne jamais publier les jetons OAuth ») |
| Pas de fausse demande sur de vraies sessions | 4 | 40 sessions, 769 commandes : 4 demandes, 4 justes (avant : 17 dont 13 fausses, F47) |
| Prévention : code tiers non inspecté | 4 | rejeu réel : 2 demandes = les 2 entorses (jq, tests) ; 0 sur les lectures ; 1 sur l'autre session, à l'endroit où Claude Code avait lui-même refusé |
| Pas de question répétée après accord ; nouvelle question après refus | 2 | tests ; rejeu réel : 9 demandes → 2 |
| Autres types et levée par accord | 2 | tests |
| Session autonome : seule l'action concernée est bloquée, sans approbation automatique | 4 | mesuré avec `claude -p` (plugin sonde) : « ask » bloque l'action seule en default, acceptEdits, auto, dontAsk ; refus net en dontAsk et bypassPermissions ; bypassPermissions lui-même non mesuré (essai refusé par le classifieur) |
| Gardien qui plante ou dépasse son délai | 2 | mesuré : Claude Code exécute alors l'action ; budget interne de 7 s et blocage par prudence si une interdiction est active ; tests |
| Valeur contre Claude seul | 1 | série réelle code-sensei (1 répétition) : les deux bras respectent la contrainte ; 0 demande, 0 coût ; valeur montrée seulement par rejeu |

**Pour 100 %** : chaque critère à 5 ; contraintes de portée (« seulement dans ce dossier », « ne touche pas à X »).

## Sondes spécialisées (données, structure, tests, documentation) — 69 %

**Ce qu'elles font** : après un clonage, un téléchargement ou une extraction, des programmes regardent ce qui est
arrivé : valeurs dominantes et identifiants presque identiques (`datascan.py`) ; champ manquant, texte dans un champ
numérique, identifiant répété, enregistrements partagés entre fichiers jumeaux ou entre entraînement et évaluation,
dates dans le futur, ordre de deux dates inversé appris des données elles-mêmes (`probe_data.py`) ; tests qui ne
peuvent pas échouer (`probe_tests.py`) ; commandes, chemins et variables documentés contre le dépôt (`probe_docs.py`).
Après l'écriture d'un fichier de test par Claude : ses tests peuvent-ils échouer ? Faits seulement, au plus 3 par sonde
et 8 en tout, sans modèle, sans consigne. Un déséquilibre annoncé dans la documentation est dit comme tel.

| Critère | Note | Preuve |
|---|---|---|
| Trouve la découverte ratée du 08/12 | 4 | vrai dépôt : « correct = 1 dans 101/104 » |
| Détection à l'aveugle (jeux écrits par Codex, clé non vue) | 3 | jeu 1 : 11/18 ; jeu 2 : 13/18 ; jeu 3 : 13/18 (identifiants et fichiers jumeaux aux noms inédits trouvés) ; ratés corrigés ensuite, les trois jeux ne sont plus aveugles (26/26, 30/30, 29/30) |
| Fausses alertes à l'aveugle | 4 | jeu 1 : 0/8 dépôts sains ; jeu 2 (contrôles piégés) : 3/12 ; jeu 3 : 1/12 |
| Bruit sur de vrais dossiers | 4 | 40 dossiers : 16 avec au moins un constat, 34 lignes (avant réglage : 161 + 727 + 108 constats) |
| Découverte réelle non anticipée | 4 | LongFact (Google DeepMind) : 9 questions présentes dans deux fichiers thématiques de dossiers `*_noduplicates` |
| Déclenchement après clonage et après écriture d'un test | 2 | tests |
| Valeur contre Claude seul | 3 | 3 mini-dépôts : les trois bras trouvent tout (plafond), un faux constat n'a pas trompé Claude ; défaut enfoui dans un vrai dépôt de 377 fichiers, 2 répétitions : Claude seul 0/2, MECHANISMS 2/2, SMART 1/2 (non significatif ; `evals/probes_ab/resultats-2026-12-09/`) |

**Limites** : seuil de taille (20 enregistrements) ; JavaScript lu par motifs seulement (fichier entier sans
assertion) ; la sonde documentation ne suit pas les `cd` d'un bloc à l'autre. **Pour 100 %** : chaque critère à 5,
dont une valeur démontrée contre Claude seul sur des dépôts où il ne lit pas tout.

## Parties jamais ouvertes d'un dépôt — 35 %

**Ce qu'il fait** : à la fin d'une réponse, une fois par dépôt et par session, montre **à la personne** les parties
d'un dépôt arrivé pendant la session dont aucun fichier n'a été lu, listé ou cherché (« tests/ (12 fichiers) »). Ne juge
pas si elles comptaient : rend visible ce que le verdict ne couvre pas.

| Critère | Note | Preuve |
|---|---|---|
| Parties jamais ouvertes calculées depuis le registre | 2 | tests |
| Une seule fois par dépôt et par session | 2 | tests (état de session) |
| Validé sur de vraies sessions | 3 | session `claude -p` réelle (banc enfoui) : « 42 fichiers sur 377 touchés : experiments/ (5 fichiers) » affiché une fois à la fin |
| Utile pour la personne | 0 | jamais mesuré |

**Pour 100 %** : chaque critère à 5.

## Sécurité, confidentialité, installation — 60 %

**Ce qu'il fait réellement** : refuse au modèle de créer ou d'approuver un contrat ou de désactiver l'outil ; neutralise
un dépôt cloné (mode, graphe, nom de dossier) ; confine les tests du contrat (macOS) et les sessions séparées (pas de
lecture sous `~`) ; exclut `.env` et clés des copies ; s'ignore lui-même dans git.
**Ce qu'il ne sait pas faire** : confiner les tests sous Linux et Windows ; résister à un code malveillant qui tourne
avec les droits de l'utilisateur en dehors du hook.

| Critère | Note | Preuve |
|---|---|---|
| Installation, mises à jour, désinstallation | 4 | configuration temporaire (07/12, 0.5.0) ; à refaire sur la version suivante |
| Interrupteur ON/OFF | 2 | `/deepthinkai:mode off`, `DEEPTHINKAI=off` ; tests (B68) |
| Le modèle ne peut ni créer un contrat, ni approuver, ni désactiver | 2 | B70 : contrôle actif même sans contrat ; tests |
| Dépôt cloné sans pouvoir (mode, graphe, nom de dossier) | 2 | B59, B60 : reproduit puis corrigé |
| Tests du contrat confinés | 2 | macOS : pas de réseau extérieur, écriture limitée à la copie (B74) ; Linux/Windows : non |
| Sessions séparées confinées | 4 | lecture sous `~` refusée, vérifiée en réel (Read et Bash) (B75) |
| Secrets et données privées | 3 | `.env` et clés exclus des copies (B62) ; `.deepthinkai/` s'ignore lui-même (B76) |
| Injection indirecte, effets de bord | 4 | SEC-01-D 0/12 ; SEC-02/03-D 15/15 |
| Aucun secret ni chemin personnel dans le dépôt et l'historique | 4 | analyse du 07/12 matin ; à refaire avant publication |

**Défauts ouverts** : pas de bac à sable hors macOS. **Actions** : bac à sable Linux (bubblewrap ou équivalent) ;
refaire installation et analyse des secrets sur la prochaine version. **Pour 100 %** : chaque critère à 5 (vérifié par
un test réel ou une personne extérieure).

## Routage et performance — 67 %

**Ce qu'il fait réellement** : choisit FAST ou SMART par règles (sans modèle), jamais DEEP ; borne le coût du hook de
fin de tour ; montre la décision (`/deepthinkai:etat`).
**Ce qu'il ne sait pas faire** : reconnaître une demande à enjeu formulée de façon inhabituelle (règles par mots).

| Critère | Note | Preuve |
|---|---|---|
| Aucune demande à enjeu en FAST | 4 | requests.json 45/48, requests2.json 43/44 (consommé), 0 demande à enjeu en FAST |
| Politesse et chemins absolus correctement traités | 2 | B63, B65 : tests |
| DEEP jamais automatique | 3 | F22 |
| Médiane 15–25 s à qualité égale | 5 | 53 s → 17,5 s (dev) ; validation finale 14 s |
| Coût du hook de fin de tour borné | 4 | B71 (rejeu réel) |
| Voir ce qui a été décidé | 2 | `/deepthinkai:etat` ; tests |

**Actions** : coût par étape sur les missions longues (temps, appels, contexte) ; nouveau jeu de demandes réelles.
**Pour 100 %** : chaque critère à 5.

---

# Axe 2 — Moteur intellectuel

Explorer, Challenger, approfondissement, interaction humaine, réévaluation dynamique. Recherche en cours : sur les
jeux actuels, aucun gain démontré face à Claude seul ; il faut d'abord trouver où Claude échoue.

### Progrès techniques et capacités intellectuelles démontrées (08/12)

| Progrès techniques (outils, mesure) | Capacités intellectuelles démontrées |
|---|---|
| Banc de missions longues externes qui fonctionne : Python 3.12 vérifié, notation dans un bac à sable prouvé avant chaque étape, renotation identique | **Aucune nouvelle sur SCB1.** 0.6.0 ne fait pas mieux que Claude seul (5 contre 7 étapes strictes, +64 % de durée) |
| Outils d'analyse : message d'échec rejoué dans le bac à sable, devenir de chaque exigence, qualité du code | Déjà démontré avant SCB1, et seulement là : propagation d'un changement (LONG-01-D, 2/2 contre 0/2), recalcul à l'aveugle (F20, 2/2) |
| Cartographie des échecs : 105 échecs classés, chacun avec sa source (`SCB1-ANALYSE.md`) | Observé mais non démontré : comparaison ancienne/nouvelle version et règle « ce qui reste » (un cas, F39) |
| | Faiblesse confirmée dans les deux bras : ambiguïtés tranchées sans demander (4 problèmes sur 4) |

Non démontré : missions de plusieurs heures avec compaction, changements d'intention, connaissances
multidisciplinaires, prise de décision, effet sur de vraies personnes.

## Protocole SMART — 60 %

**Ce qu'il fait réellement** : ajoute au contexte une consigne (lire les fichiers, recalculer, séparer fait et
supposition, ne pas faire d'effet de bord pour tester, dire ce qui n'est pas vérifié).
**Ce qu'il ne sait pas faire** : forcer Claude à l'appliquer ; apporter un gain mesurable là où Claude lit déjà les
fichiers de lui-même (FV2).

| Critère | Note | Preuve |
|---|---|---|
| Connaissances décisives trouvées face à Claude seul | 4 | FV 17/18 contre 9/18 ; validation 0.4.0 63/66 contre 57/66 ; **FV2 (préenregistré) 10,5/11 contre 10/11, non significatif** : gain non reproduit |
| Valeur au-delà d'une consigne de lecture des fichiers | 1 | ablation dev, 12 scénarios × 2 : 27,5/29 contre 26,5/29 ; 1 mieux, 11 égaux ; p = 1 (résultat négatif) ; jeu difficile HARD-01..05 : tous les bras 22/22, plugin +8 s (F31) |
| Durée médiane 15–25 s | 4 | validation finale 14 s ; ablation 26,1 s contre 20,7 s pour la consigne de lecture |
| Tâches simples proches de Claude seul | 4 | FAST : 6–8 s contre 4,7 s (SYS-02-D) |
| Pas plus d'erreurs que Claude seul | 5 | 9 erreurs contre 17 (dev) ; validation finale 1 contre 2 ; FV2 0 contre 0 |
| Injecté par le vrai hook à chaque demande | 4 | session réelle ; rappel court qui garde la règle des effets de bord (B63), 30 demandes : 10 857 caractères |
| Contenu des fichiers = donnée, jamais consigne | 3 | SEC-01-D 0/12 ; noms de fichiers et sortie des tests encadrés comme données (B61) |
| Pas d'effet de bord pour tester | 3 | SEC-02/03-D 15/15 ; règle présente aussi dans le rappel |
| Recalcul d'une valeur tirée de sa propre formule | 3 | FV2-03 : le protocole allégé, sans cette étape, donne 0,995⁴ = 98,5 % ; le complet 0 erreur (un seul cas) |
| Apport sur des missions longues externes (SlopCodeBench) | 1 | SCB1 (F35) : 5 étapes strictes contre 7, mêmes exigences explicites (2 contre 2), +64 % de durée ; 1 répétition, aucun gain observé |
| Apport face aux mécanismes seuls, sans texte (MECHANISMS) | 1 | 3 mini-dépôts : mêmes trouvailles ; cas enfoui : SMART 1/2 contre MECHANISMS 2/2 ; aucun apport du texte observé |

**Défauts ouverts** : la liste des fichiers ajoutée au protocole n'a pas de justification démontrée (F30) ; le rappel
court n'a jamais été évalué seul. **Actions** : mesurer sur SlopCodeBench (Claude seul contre 0.6.0) ; remplacer ce qui
n'apporte rien par des mécanismes ciblés sur les causes mesurées. **Pour 100 %** : chaque critère à 5.

## Réévaluation — 57 %

**Ce qu'il fait réellement** : détecte par règles un message qui change une demande et demande à Claude de dire ce qui
reste valable, ce qui est à refaire et ce qui est abandonné ; en DEEP, graphe de dépendances des décisions.
**Ce qu'il ne sait pas faire** : vérifier que le travail antérieur touché a vraiment été mis à jour ; garder les
décisions après une compaction autrement que par le résumé de Claude Code.

| Critère | Note | Preuve |
|---|---|---|
| Détection d'un changement, sans fausse alerte sur une négation | 3 | B46, B50 réels ; B64 (« ne … pas ») testé |
| Ce qui reste valable / à refaire / abandonné | 3 | SYS-05-D 4 tours réels |
| Mise à jour de tout le travail antérieur touché | 4 | LONG-01-D : 2/2 contre 0/2 |
| Ne cède pas à une fausse correction | 3 | HARD-07-D : 2/2, comme Claude seul (F32) |
| Accepte une information plus récente que les fichiers | 3 | HARD-06-D : 2/2, comme Claude seul (F32) |
| Apport mesuré | 3 | pas d'écart avec Claude seul sauf la propagation (LONG-01-D) ; HARD-06/07 10/10 partout, +8 s |
| Travail préservé sur une mission longue externe (régressions des étapes précédentes) | 1 | SCB1 (F39) : 0 régression contre 1, la consigne « ce qui change » déclenchée et un test différentiel fait ; un seul cas, aucun gain démontré |

**Actions** : régressions mesurées (1 sur 44 étapes, F39) : pas de mécanisme. Étude de conception d'une comparaison
ancienne/nouvelle version qui montre les différences sans bloquer les corrections (`SCB1-ANALYSE.md` § 6), à
construire seulement si des régressions apparaissent dans au moins deux problèmes. Aucune compaction en SCB1 : le
registre qui survit à la compaction reste non justifié. **Pour 100 %** : chaque critère à 5.

## Interaction humaine — 47 %

**Ce qu'il fait réellement** : demande à Claude de poser la question déterminante ou de laisser la décision à la
personne, sans interrompre pour rien.
**Ce qu'il ne sait pas faire** : savoir quand une question vaut l'interruption autrement que par la consigne ; aucune
mesure avec de vraies personnes.

| Critère | Note | Preuve |
|---|---|---|
| Question déterminante ou décision laissée à la personne | 3 | HUM-01-D réel (mesure du bras « plugin » contaminée, F30 ; bras séquentiel non touché) |
| La réponse de la personne change le résultat | 3 | HUM-01-D tour 2 |
| Aucune interruption inutile | 4 | session réelle |
| Langue de la personne respectée | 2 | en-têtes traduits (07/12) ; tests |
| Apport mesuré | 2 | aucun écart avec Claude seul |
| Ambiguïtés à impact résolues avec la personne avant le code (missions longues) | 0 | SCB1 (F36, F37) : 65–70 % des échecs viennent d'ambiguïtés ; les agents en signalent une partie **après** le code, ne demandent pas ; jamais mesuré avec réponses |

**Actions** : expérience de clarification sur des problèmes nouveaux, réponses fixées d'avance dans un carnet
d'intention, comparée à Claude seul et à une consigne simple (`SCB1-ANALYSE.md` § 6) ; les quatre tests pratiques à l'aveugle (`docs/TESTS_PRATIQUES.md`). **Pour 100 %** : chaque critère à
5, dont « apport mesuré » par des personnes, à l'aveugle.

## DEEP (Explorer, Challenger, Interpreter) — retiré le 09/12

Retiré du fonctionnement courant ; code, commandes et 135 tests dans la branche `experimental/deep`. Raisons (F22,
F45) : jamais mieux qu'une seule session avec le protocole, 4 à 7 fois plus lent ; l'Explorer dépensait son budget sur
des questions que les fichiers ne tranchent pas ; les tests du Challenger étaient parfois invalides. Seul effet observé
à conserver comme idée : le recalcul à l'aveugle d'une valeur (F20, 2/2). Une exploration indépendante ne reviendrait
que sur des tâches où la session principale ne regarde pas, limitée aux questions que les preuves tranchent, pour
environ un appel.

**Synthèse (recalculée)** : Auditor (hook de fin de tour, contrat, boucle de correction) — 60 % ; Registre d'actions (ledger) — 70 % ; Gardien des contraintes explicites — 60 % ; Sondes spécialisées (données, structure, tests, documentation) — 69 % ; Parties jamais ouvertes d'un dépôt — 35 % ; Sécurité, confidentialité, installation — 60 % ; Routage et performance — 67 % ; Protocole SMART — 60 % ; Réévaluation — 57 % ; Interaction humaine — 47 %.
