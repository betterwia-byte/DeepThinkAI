---
description: "DEEPTHINKAI — choisir la profondeur pour ce dossier : fast (Claude répond directement, vérifications gardées), smart (protocole de preuve dans la même session : fichiers lus, affirmations testées ; quelques secondes de plus), mechanisms (aucun texte ajouté : seuls les mécanismes logiciels agissent), auto (fast ou smart selon ta demande), off (DeepThinkAI désactivé pour ce dossier), on (réactivé)."
argument-hint: "fast|smart|mechanisms|auto|off|on"
allowed-tools: Bash(python3:*)
disable-model-invocation: true
---
!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/deepthinkai/scripts/route.py" set $ARGUMENTS .`

Affiche ce résultat tel quel, sans rien ajouter. Le Vérificateur (hook de fin de tour) et le contrôle avant écriture
restent actifs dans tous les modes sauf off. Pour tout désactiver partout : variable d'environnement DEEPTHINKAI=off.
