# DeepThinkAI

[![tests](https://github.com/betterwia-byte/DeepThinkAI/actions/workflows/tests.yml/badge.svg)](https://github.com/betterwia-byte/DeepThinkAI/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/betterwia-byte/DeepThinkAI?color=ceb04d)](https://github.com/betterwia-byte/DeepThinkAI/releases)
[![license: MIT](https://img.shields.io/badge/license-MIT-1b1d1d)](LICENSE)
![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-a8382b)

**Un plugin Claude Code qui compare ce que Claude *dit* avoir fait avec ce qu'il a *vraiment* fait.**

<p align="center"><img src="docs/assets/demo.svg" alt="Claude affirme avoir décompilé une appli Android avec JADX et Ghidra ; DeepThinkAI montre que Ghidra n'a jamais été lancé, seulement téléchargé." width="880"></p>

Quand un assistant IA écrit « j'ai lancé les tests » ou « j'ai lu tous les fichiers », on doit en général le croire
sur parole. DeepThinkAI lit le journal de la session et vous prévient quand les deux ne concordent pas. Il bloque
aussi les actions que vous avez explicitement interdites, et montre ce que Claude n'a jamais ouvert. Tout tourne en
local, sans appel supplémentaire au modèle.

Par [BetterwAI](https://github.com/betterwia-byte) · licence MIT · version 0.7.0 (expérimentale) · Python 3.9+, bibliothèque
standard seulement · [English version](README.md)

---

## Ce que vous voyez

À la fin d'une réponse, DeepThinkAI se tait, sauf si quelque chose ne colle pas. Ici, Claude affirme avoir utilisé un
outil qu'il a seulement téléchargé :

```text
DeepThinkAI — Vérification
ÉCART entre ce que l'IA dit et son journal — « J'ai décompilé l'application avec JADX et Ghidra. »
  ⚠ Ghidra : jamais lancé dans ce journal (seulement cherché, installé ou cité dans une commande)
Travail visible dans ce journal : 1 source récupérée · 2 commandes · aucun fichier lu.
Présent dans le journal ≠ réussi ; absent de ce journal ≠ jamais fait.
```

## Ce qu'il fait

| | Rôle | Quand |
|---|---|---|
| **Auditeur** | Compare le dernier message de Claude avec le journal : outils annoncés mais jamais lancés, fichiers annoncés comme lus mais jamais ouverts, « je ne peux pas » dit sans avoir regardé ce qui est installé. | Après chaque réponse |
| **Garde-fou** | Retient vos interdictions mot pour mot (« n'exécute pas de code tiers », « pas de réseau », « ne supprime rien ») et vous demande avant qu'une commande en enfreigne une, y compris de façon indirecte (`make`, `npm`, `| sh`, `find -exec`…). | Avant chaque commande |
| **Sondes** | Examinent un dépôt dès son arrivée : identifiants en double, dates impossibles, valeurs dominantes, tests qui ne peuvent pas échouer, fichiers cités par le README mais absents. | Après un clonage ou un téléchargement |
| **Couverture** | Liste les parties d'un dépôt que Claude n'a jamais ouvertes. | Une fois, en fin de tour |
| **Contrat de preuves** (facultatif) | Protège vos tests, les relance lui-même à chaque fin de réponse et fait continuer Claude tant qu'ils échouent (deux fois au plus). | `/deepthinkai:contrat` |
| **Protocole de preuve** (mode SMART) | Une courte consigne : lire les fichiers utiles, tester les affirmations décisives, recalculer ses propres formules. | Demandes à enjeu |

## Installation

```bash
claude plugin marketplace add betterwia-byte/DeepThinkAI
claude plugin install deepthinkai@deepthinkai
```

Ou, dans Claude Code : `/plugin marketplace add betterwia-byte/DeepThinkAI`, puis `/plugin`.

- Pour un essai d'une seule session : cloner le dépôt, puis `claude --plugin-dir ./DeepThinkAI`.
- Désinstaller : `claude plugin uninstall deepthinkai@deepthinkai`, puis `claude plugin marketplace remove deepthinkai`.

## Commandes

| Commande | Rôle |
|---|---|
| `/deepthinkai:verifier` | Audit complet de la session en cours. |
| `/deepthinkai:mode fast\|smart\|mechanisms\|auto\|off\|on` | Choisir le mode pour ce dossier (`auto` par défaut). `off` le fait taire ici ; `DEEPTHINKAI=off` partout. |
| `/deepthinkai:etat` | Indique s'il est actif, le mode, et pourquoi la dernière demande a été traitée ainsi. |
| `/deepthinkai:contrat` | Démarre le contrat de preuves (protège et relance vos tests). |
| `/deepthinkai:approuver R<n>` · `/deepthinkai:confirmer R<n>` | Approuver une commande de vérification, ou confirmer une vérification humaine demandée par le contrat. |

## Modes

| Mode | Ce qui tourne | Temps en plus |
|---|---|---|
| **FAST** | Seulement les mécanismes (auditeur, garde-fou, sondes). Choisi pour les tâches mécaniques : renommer, mettre en forme, traduire. | 0–3 s |
| **SMART** (par défaut) | Les mécanismes + le protocole de preuve dans votre session. | 3–6 s |
| **MECHANISMS** (à la main) | Les mécanismes seuls, jamais de texte ajouté. | 0–3 s |

Le choix automatique repose sur des signaux de la demande (une affirmation assurée, une décision, un enjeu), jamais
sur sa longueur.

## Est-ce que ça marche ? Le résumé honnête

- **L'auditeur repère les fausses déclarations de travail.** Sur de vraies sessions, il a repéré un outil annoncé mais
  jamais lancé, et 5 phrases « je n'ai pas accès » sur 5 alors que l'accès existait. Il donne aussi de fausses
  alertes (2 sur 6 lors du dernier contrôle) : ses signaux sont des choses à regarder, pas des verdicts.
- **Il ne repère pas les résultats faux.** Une affirmation conforme au journal peut quand même être fausse. Le contrat
  de preuves sert à ce cas : il relance vos tests lui-même.
- **Le gain du protocole SMART sur la qualité des réponses n'est pas établi.** Il a beaucoup aidé quand Claude
  répondait sans ouvrir les fichiers (17/18 contre 9/18), mais sur une seconde validation préenregistrée Claude seul
  faisait déjà le travail, et une simple consigne « lis les fichiers » obtenait à peu près le même score.
- **Les sondes trouvent des défauts implantés** (11/18 et 13/18 sur des jeux à l'aveugle écrits par un autre modèle),
  avec quelques fausses alertes (0/8, 3/12).

Tous les chiffres, méthodes et résultats défavorables : [`docs/RESULTS.md`](docs/RESULTS.md) ·
échecs connus : [`docs/FAILURE_CASES.md`](docs/FAILURE_CASES.md) · maturité de chaque partie :
[`docs/MATURITY.md`](docs/MATURITY.md).

## Limites

- Il ne reconnaît que les affirmations écrites en français et en anglais ; une affirmation non reconnue n'est pas vérifiée.
- Le garde-fou est un filet de sécurité, pas une barrière de sécurité : des formes de commande inhabituelles peuvent passer.
- « Présent dans le journal » ne veut pas dire « réussi », et « absent du journal » ne veut pas dire « jamais fait ».
- Les scénarios ont été écrits par les auteurs de l'outil et notés par des modèles : ce n'est pas une preuve de supériorité générale.

## Contenu du dépôt

| Dossier | Contenu |
|---|---|
| [`.claude-plugin/`](.claude-plugin) | Manifestes du plugin et de la marketplace |
| [`hooks/`](hooks) · [`commands/`](commands) · [`skills/deepthinkai/`](skills/deepthinkai) | Le plugin : hooks, commandes, scripts Python |
| [`tests/`](tests) | Tests : `python3 -m unittest discover -s tests -t .` (aucun appel au modèle) |
| [`evals/`](evals) | Jeux d'évaluation figés, banc d'essai, résumés des résultats |
| [`demos/`](demos) | Trois démos reproductibles avec des données fictives |
| [`docs/`](docs) | Méthode, décisions, résultats, échecs (voir [`docs/README.md`](docs/README.md)) |

## Contribuer et sécurité

Les tickets et propositions de modification sont bienvenus : voir [`CONTRIBUTING.md`](CONTRIBUTING.md). Pour signaler
une faille en privé : [`SECURITY.md`](SECURITY.md).

## Soutenir le projet

Si DeepThinkAI a repéré quelque chose pour vous, une ⭐ sur ce dépôt aide d'autres utilisateurs de Claude Code à le
trouver. Les fausses alertes et les cas ratés sont tout aussi utiles : [ouvrir un ticket](https://github.com/betterwia-byte/DeepThinkAI/issues/new/choose).

## Licence

[MIT](LICENSE) — © 2026 BetterwAI.
