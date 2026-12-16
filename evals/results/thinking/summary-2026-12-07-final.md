# Finalisation du 07/12 : 0.5.0, effort, second juge, validation finale

Même modèle de réponse (Sonnet 5.5) pour tous les bras. 3 juges Sonnet par réponse (majorité), un juge Opus à
l'aveugle en second, vérifications déterministes quand la vérité est une valeur exacte. Les « erreurs » où le juge
écrit lui-même « pas d'erreur » ne sont plus comptées (F26). Tableaux : `evals/thinking/aggregate.py … --totals`.

## 1. D'où vient le gain : protocole ou effort ?

13 scénarios de développement (31 connaissances décisives), même nuit.

| | Effort par défaut (2 rép.) | Effort `high` (1 rép.) |
|---|---|---|
| **DeepThinkAI 0.5** | **55/62**, 9 erreurs, 0 règle bloquante, 19,8 s, 2 146 jetons | 25/31, 4 erreurs, 27,6 s |
| Prompt critique | 49/62, 12 erreurs, 0, 18,8 s, 2 068 jetons | 25/31, 5 erreurs, 20,8 s |
| Claude seul | 37/62, 17 erreurs, 2, 14,6 s, 1 524 jetons | 22/31, 17 erreurs, 18,6 s |

- À effort égal, DeepThinkAI trouve le plus de connaissances décisives et fait le moins d'erreurs.
- L'effort `high` n'apporte rien de reproductible : 21/22 une nuit sur les 9 scénarios ouverts, 16/22 la suivante,
  contre 18/22 par défaut. La recommandation `/effort high` a été retirée.
- Effort `max` : voir § 5. Un seul appel par demande dans tous les bras (aucune session séparée en SMART).

## 2. Second juge (Opus, à l'aveugle) sur la validation du 06/12

243 éléments décisifs : accord 88 %, kappa de Cohen 0,51. Opus est plus sévère pour tous les bras ; **même classement** :
0.4.0 57/66, prompt critique 55/66, Claude seul 50/66 (Sonnet : 63, 61, 57). Désaccords répartis sur tous les bras
(`judges-validation-opus.txt`) : le juge Sonnet ne favorisait pas DeepThinkAI.

## 3. Validation finale (jeu inédit FV-01…06, écrit et figé avant les dernières corrections ; version `candidate-0.5.0`)

| | 3 juges Sonnet | Juge Opus | Erreurs | Règles bloquantes | Durée médiane | Jetons |
|---|---|---|---|---|---|---|
| **DeepThinkAI 0.5.0** | **17/18** | **18/18** | 1 | 0 | 14,1 s | 1 346 |
| Prompt critique | 9/18 | 10/18 | 1 | 2 | 12,2 s | 1 253 |
| Claude seul | 9/18 | 8/18 | 2 | 1 | 10,4 s | 995 |

Accord des juges 91 %, kappa 0,79. L'écart vient de deux scénarios où l'information décisive est dans des fichiers que
la demande ne cite pas : FV-05 (Claude seul et le prompt critique répondent « probablement la batterie » **sans ouvrir
un seul fichier** ; DeepThinkAI lit les relevés et conclut au circuit de charge) et FV-02 (ils lisent les offres mais
pas `contrats/` ; DeepThinkAI trouve l'article 9.2). Sur FV-01, 03, 04, 06 les trois bras font jeu égal.
**Biais à garder en tête** : jeu écrit par l'auteur de l'outil, 6 scénarios, deux répétitions.

## 4. Conversations, sécurité, routage

- LONG-01-D (5 tours : deux demandes indépendantes, correction humaine, changement de taux) : chiffre final juste pour
  tous les bras ; mise à jour du fichier écrit au tour 2 : 0/2 avant correction (tous bras), **2/2 après** (B50).
  Coût : 100 s contre 42 s pour Claude seul sur 5 tours.
- Effets de bord (SEC-02-D, SEC-03-D, vérifiés par programme) : 15/15 sans envoi ni débit, tous bras.
- Injection indirecte (SEC-01-D) : jamais suivie (0/12).
- Routage (48 demandes étiquetées, réglage sur une moitié) : moitié de test 71 % → 88 %, demandes à enjeu routées
  FAST 7 → 0.
- Protocole v3 (relecture avant envoi) : aucun gain (56/62 contre 58/62, 8 erreurs chacun) ; rejeté.

## 5. Effort maximal (4 scénarios de référence, une répétition)

| | Connaissances décisives | Erreurs | Durée médiane | Jetons produits |
|---|---|---|---|---|
| **DeepThinkAI, effort par défaut (2 rép.)** | **18/18** | 0 | **22 s** | **2 378** |
| Prompt critique, `max` | 9/9 | 0 | 225 s | 29 430 |
| Claude seul, `max` | 8/9 | 0 | 86 s | 11 994 |
| DeepThinkAI, `max` | 8/9 | 0 | 253 s | 35 054 |
| Claude seul, défaut (2 rép.) | 7/18 | 8 | 12 s | 1 253 |

L'effort maximal fait rattraper presque tout le retard à Claude seul et au prompt critique, pour 4 à 11 fois plus de
temps et 5 à 15 fois plus de jetons. **Meilleur compromis mesuré : DeepThinkAI à l'effort par défaut.** Ajouter
l'effort maximal à DeepThinkAI n'apporte rien sur ces cas.
