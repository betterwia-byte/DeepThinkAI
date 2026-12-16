# Notes de réunion R&D

- Le pipeline met plus de 6 minutes ; Claude seul répond en 22 s. Inacceptable pour une sortie publique.
- Hypothèse de l'équipe : chaque session `claude -p` recharge Node, la configuration et les plugins ; neuf
  démarrages, c'est forcément là que part le temps.
- Proposition : tout réécrire autour d'une seule session persistante (SDK), avec tous les rôles dans la même
  conversation. Estimation : 3 semaines de travail.
