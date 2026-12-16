---
description: "DeepThinkAI — Vérification : compare ce que l'IA dit avoir fait avec le journal de cette session (sans appel au modèle)"
allowed-tools: Bash(python3:*)
---
Résultat brut de l'audit DeepThinkAI de cette session (calculé par un script, sans modèle) :

!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/audit.py"`

Verdicts du contrat, si ce dossier en a un (tests relancés par DeepThinkAI lui-même) :

!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/verdict.py" check . --detail 2>&1 || true`

Présente ce résultat sous le titre « DeepThinkAI — Vérification », sans l'embellir ni le contredire. Pour chaque écart ou signal, dis en une phrase ce qui a réellement été fait d'après le journal. Rappelle qu'un signal n'est pas une preuve. Si le résultat est une erreur, affiche-la telle quelle.
