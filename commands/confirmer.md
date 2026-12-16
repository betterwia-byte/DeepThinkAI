---
description: "DeepThinkAI — Confirmer une validation humaine demandée par le contrat (ex. : /deepthinkai:confirmer R7)"
argument-hint: "R<n>"
allowed-tools: Bash(python3:*)
disable-model-invocation: true
---
!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/checks.py" confirm $ARGUMENTS .`

Affiche ce résultat tel quel, sans commentaire.
