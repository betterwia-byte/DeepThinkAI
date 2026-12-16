---
description: "DeepThinkAI — Approuver une commande de vérification proposée dans le contrat (ex. : /deepthinkai:approuver R5)"
argument-hint: "R<n>"
allowed-tools: Bash(python3:*)
disable-model-invocation: true
---
!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/checks.py" approve $ARGUMENTS .`

Affiche ce résultat tel quel. Rappelle en une phrase que DeepThinkAI lancera cette commande sur une copie du dossier à
chaque vérification.
