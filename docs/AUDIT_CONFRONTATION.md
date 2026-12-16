# Audit contradictoire multi-IA du 07/12 — confrontation

**Modèles réellement utilisés** : Opus 5.5 (7 rôles), Sonnet 5.5 (6 rôles sur 7 ; « utilisateur » perdu à la limite de
quota), Haiku 5.5 (3 rôles sur 7 ; 4 perdus à la limite de quota). **Non disponibles** : Fable 5.2 (crédits payants,
refusé : aucune dépense), GPT, Gemini, DeepSeek (aucun accès sans fournisseur tiers ni transmission de données). Tous
les auditeurs sont de la même famille de modèles que l'outil audité : leurs biais communs ne sont pas contrôlés.

**Méthode** : chaque rôle dans sa propre session, sur une copie du dépôt sans le jeu réservé FV2, sans voir les autres
audits. 16 audits terminés, 124 constats. L'accord de plusieurs modèles n'est pas traité comme une preuve : chaque
constat retenu a été **reproduit** (test qui échoue, mesure, rejeu) avant correction ; un constat non reproduit est
noté comme tel. Détails et mesures : `docs/FAILURE_CASES.md` (itérations 14 et 15).

## Constats relevés par plusieurs modèles

| Constat | Modèles | Vérification | Issue |
|---|---|---|---|
| Le gain mesuré vient peut-être de « lis les fichiers », pas du protocole | Opus, Sonnet, Haiku | ablation dev, puis FV2 préenregistré | confirmé en dev (26,5/29 contre 27,5/29) ; FV2 en cours |
| Banc : le bras plugin ne reçoit pas le contexte comme le vrai hook | Opus, Sonnet | relecture du code | confirmé et pire que signalé : aucun contexte sur les scénarios à plusieurs messages (F30) |
| Routage : politesse ou verbe simple en tête → FAST | Opus, Sonnet, Haiku | reproduit en partie | « super, envoie… » corrigé ; « ok, supprime… » ne se reproduisait plus |
| `_CHANGE` se déclenche sur une négation ordinaire | Opus, Sonnet, Haiku | reproduit | corrigé (B64) |
| DEEP manuel relancé sur « merci » | Opus, Sonnet | reproduit | corrigé (B65) |
| Dépôt cloné : mode imposé, injection par le nom de dossier | Opus, Sonnet | reproduit (fichier témoin créé) | corrigé (B59, B60) |
| Noms de fichiers et sortie des tests injectés comme consignes | Opus, Sonnet | reproduit | corrigé (B61) |
| Rappel court sans la règle des effets de bord | Opus, Sonnet | vérifié | corrigé (B63) |
| Hook de fin de tour : coût qui croît plus vite que la session | Opus, Sonnet | mesuré | confirmé, corrigé (B71 : 578 s → 179 s sur 59 vraies sessions) |
| Pas de budget de temps sous le plafond de 90 s | Opus, Sonnet | lecture et test | corrigé (B72) |
| Tests du contrat exécutés sans bac à sable | Opus, Sonnet | reproduit | corrigé sur macOS seulement (B74) |
| Projets non-Python : échec permanent | Opus, Sonnet | reproduit | corrigé (B67, B79) |
| `tests/` sans `__init__.py` : échec permanent | Sonnet, Haiku | reproduit | corrigé (B67) |
| Lien symbolique cassé qui arrête l'Auditor | Opus, Sonnet | reproduit | corrigé le matin (b025760) |
| Le modèle peut créer son contrat ou ses approbations | Opus, Sonnet | reproduit | corrigé pour les voies directes (B58, B70) ; un script écrit exprès reste possible |
| Sans contrat, l'Auditor ne fait pas corriger Claude | Opus, Sonnet, Haiku | précision mesurée sur vraies sessions | non changé (D27) : 1 écart juste sur 3 |
| Code DEEP volumineux sans gain mesuré | Opus, Sonnet, Haiku | mesures F18, F22 | confirmé ; suppression à décider par la personne |

## Constats d'un seul modèle

| Constat | Modèle | Vérification | Issue |
|---|---|---|---|
| R1 imitable par une fausse sortie de tests | Sonnet | reproduit (PASS sur code cassé) | corrigé (B73) |
| Approbation valable si la commande change | Sonnet | reproduit | corrigé (B58) |
| Sessions séparées : lecture partout | Opus | vérifié en réel après correction | corrigé (B75) |
| Archives sans `.gitignore` | Sonnet | vérifié | corrigé (B76) |
| `1> fichier` invisible | Opus | reproduit | corrigé (B77) |
| Binaire `claude` choisi par tri alphabétique | Sonnet | vérifié | corrigé (B77) |
| Suite de tests dépendante de l'environnement | Opus, Sonnet | reproduit | corrigé (B77) |
| Affirmations anglaises sans sujet non contrôlées | Opus | reproduit en partie | corrigé ; l'autre moitié non reproduite (B78) |
| Français imposé dans une session anglaise | Opus | vérifié | corrigé (en-têtes traduits) |
| Aucun interrupteur, rien pour voir la décision | Opus | vérifié | corrigé (`mode off`, `/deepthinkai:etat`) |
| « Les fichiers priment » nuisible quand le fichier est périmé | Opus | scénario HARD-06 | non confirmé : 2/2 pour le plugin (F32) |
| Contrôle avant écriture : empreintes recalculées à chaque appel | Sonnet | mesuré : 46 ms avec 500 fichiers | mineur, non corrigé |
| « 4 tests échouent » | Haiku | clone neuf : 0 échec | non reproduit |
| Statistiques présentées plus fortes qu'elles ne sont | Opus, Haiku | relecture | corrigé le matin (unité = scénario) |

## Angles morts communs

Aucun auditeur n'a vérifié ce que le modèle de base fait **sans** DeepThinkAI sur des cas difficiles ; c'est la mesure
qui a le plus changé l'image de l'outil (F31, F32 : Claude seul saturé). Aucun n'a testé une vraie session longue avec
compaction, ni un usage par une autre personne que l'autrice. Ces deux points relèvent de l'évaluation humaine à
l'aveugle (`docs/TESTS_PRATIQUES.md`).
