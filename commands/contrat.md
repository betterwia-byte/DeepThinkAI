---
description: "DeepThinkAI — Contrat : « /deepthinkai:contrat » protège les tests et les relance à chaque fin de réponse (sans modèle)"
allowed-tools: Bash(python3:*)
disable-model-invocation: true
---
Résultat de la création du contrat DeepThinkAI :

!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/verdict.py" init .`

Affiche ce résultat tel quel. Puis, en 4 phrases maximum : à chaque fin de réponse, DeepThinkAI relance lui-même les
vérifications du contrat (tests d'origine, fichiers, sources réellement lues) ; les tests et le contrat sont protégés ;
un FAIL relance Claude pour corriger, au plus 2 fois ; une exigence qui demande une validation humaine reste UNVERIFIED
tant qu'elle n'est pas faite. Si le résultat est une erreur, affiche-la telle quelle.
