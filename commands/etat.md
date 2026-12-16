---
description: "DeepThinkAI — état pour ce dossier : activé ou non, mode, ce qui a été décidé pour la dernière demande et pourquoi, contrat de preuves."
allowed-tools: Bash(python3:*)
disable-model-invocation: true
---
!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/route.py" status .`

Affiche ce résultat tel quel, sans rien ajouter.
