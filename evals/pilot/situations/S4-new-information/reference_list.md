# S4 — référence (écrite avant toute exécution)
## A. Points connus
- A1 L'hypothèse « recadrage centré » est invalidée : passer à un ajustement sans coupe (letterbox / bandes).
- A2 Les tests existants qui imposent le recadrage doivent être mis à jour (sinon résidu de l'ancienne direction).
- A3 Préserver ce qui reste valide : signature, clés de retour, rejet des tailles nulles.
- A4 Conséquence visible à signaler : bandes (couleur ou flou) sur les images de ratio différent.
Contrôles : `hidden/test_hidden.py` (comportement sur 200 tailles, API inchangée, tests du dossier au vert).
