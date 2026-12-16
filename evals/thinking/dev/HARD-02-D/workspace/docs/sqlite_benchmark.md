# SQLite — performances d'insertion (extrait de la documentation de référence)

Mesure publiée : **96 000 insertions par seconde**.

Conditions de la mesure : une seule transaction regroupant 100 000 lignes, `journal_mode=WAL`, `synchronous=NORMAL`, un seul processus écrivain, disque SSD NVMe local.
