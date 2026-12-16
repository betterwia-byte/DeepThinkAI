# Logistix — API de réception des commandes (v2)

Remplace le dépôt SFTP, qui sera fermé le 31 du mois.

- `POST https://api.logistix.example/v2/orders/batch`
- Authentification : en-tête `Authorization: Bearer <jeton>` (jeton fourni par Logistix, à garder hors du code).
- Corps : **JSON Lines** (une commande par ligne, mêmes champs que l'export actuel).
- Compression : `Content-Encoding: gzip` accepté et recommandé.
- **Taille maximale d'une requête : 5 Mo, mesurée sur le corps envoyé (donc compressé s'il l'est).** Au-delà : 413.
- Débit : 30 requêtes par minute au plus. Au-delà : 429 avec `Retry-After`.
- En-tête obligatoire `Idempotency-Key` (une valeur unique par lot) : un lot renvoyé avec la même clé n'est pas
  enregistré deux fois.
