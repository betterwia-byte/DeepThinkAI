# Spécification du panier (extrait)

1. `total()` renvoie le total TTC **des articles**, remise comprise, arrondi au centime (arrondi commercial : 0,005
   s'arrondit au centime supérieur). L'arrondi se fait **une seule fois, sur le total**, pas ligne par ligne.
2. Livraison : 4,90 € TTC, offerte quand le total TTC des articles **après remise** atteint 50,00 € (50,00 € inclus).
   La remise ne s'applique jamais à la livraison.
3. Le montant à payer (articles + livraison) est donné par `total_a_payer()`. `total()` ne change pas de sens :
   d'autres services (factures, statistiques) l'utilisent comme total des articles.
