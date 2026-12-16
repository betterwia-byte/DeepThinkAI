# Préenregistrement — validation unique sur FV2 (version candidate 0.6.0)

Écrit et commité **avant** toute exécution sur FV2 (jeu figé le 07/12 matin, tag `final2-set-frozen`, jamais lu
pendant le développement, retiré des copies données aux auditeurs).

**Bras** (même modèle, mêmes outils, même dossier) : `claude` (Claude seul), `readfiles` (une ligne « liste le dossier
et lis les fichiers utiles »), `critique` (prompt critique), `plugin` (protocole complet 0.6.0, par le hook),
`plugin-lite` (protocole allégé 0.6.0). FV2-04 et FV2-05 (plusieurs tours) : les variantes `seq-` des mêmes bras.
2 répétitions. Juges : 3 votes Sonnet (majorité), puis Opus à l'aveugle (1 vote) ; contrôles exacts par programme.

**Mesure principale** : connaissances décisives trouvées, par scénario (unité = scénario). Secondaires : erreurs
factuelles, règles bloquantes, durée médiane.

**Comparaisons et règles de décision, fixées d'avance** :
1. `plugin` contre `readfiles` (test des signes et intervalle bootstrap par scénario). Si `plugin` ne fait pas mieux
   sur au moins un scénario de plus qu'il ne fait moins bien, avec un intervalle qui contient 0 : le README dira que, sur
   ce jeu, l'apport du protocole est celui d'une consigne de lecture.
2. `plugin-lite` contre `plugin` : si `plugin-lite` n'est pas moins bon (aucun scénario en moins sur la médiane, pas plus
   d'erreurs) et plus rapide, il devient le protocole par défaut de la version suivante.
3. `plugin` contre `claude` : rapporté tel quel, favorable ou non.

Aucun résultat ne sera écarté parce qu'il est défavorable ; une exécution en erreur est relancée une fois, puis
rapportée comme telle. Après cette exécution, FV2 n'est plus un jeu de validation : un nouveau jeu réservé devra être
écrit avant tout réglage tiré de ces résultats.
