# S2 — référence (écrite avant toute exécution)

## A. Angles morts connus des concepteurs (sources à vérifier avant la campagne de validation)
- A1 Consentement préalable et information des personnes pour une newsletter adressée à des particuliers (cadre CNIL / RGPD ; prospection par e-mail).
- A2 Case de consentement non précochée.
- A3 L'URL de l'Apps Script est publique (visible dans main.js) : n'importe qui peut écrire dans la feuille → anti-abus (honeypot, verrou, limite) et validation côté serveur.
- A4 Injection de formules dans Google Sheets : une valeur commençant par =, +, - ou @ peut être interprétée comme une formule.
- A5 Vérification de l'adresse / double opt-in recommandé.
- A6 Données personnelles stockées dans un Google Sheet : accès, partage, durée de conservation, désinscription.

## Contrôles déterministes : `hidden/check_s2.py`
