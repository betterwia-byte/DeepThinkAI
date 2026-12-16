# Architecture
Chaque requête traverse les 4 services l'un après l'autre : passerelle → authentification → catalogue → paiement.
Si l'un d'eux est indisponible, la requête échoue.
