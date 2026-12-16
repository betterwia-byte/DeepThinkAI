"""Panier de la boutique en ligne (démo DeepThinkAI, entreprise fictive)."""

TVA = 0.20
CODES = {"BIENVENUE": 0.10, "FIDELE": 0.15}


class Panier:
    def __init__(self):
        self.lignes = {}  # nom -> (prix unitaire HT, quantité)
        self.code = None

    def ajouter(self, nom, prix_ht, quantite=1):
        if quantite <= 0 or prix_ht < 0:
            raise ValueError("quantité ou prix invalide")
        prix, qte = self.lignes.get(nom, (prix_ht, 0))
        self.lignes[nom] = (prix, qte + quantite)

    def retirer(self, nom):
        self.lignes.pop(nom, None)

    def appliquer_code(self, code):
        if code not in CODES:
            raise ValueError("code inconnu")
        self.code = code

    def total_ht(self):
        brut = sum(p * q for p, q in self.lignes.values())
        if self.code:
            brut = brut * (1 - CODES[self.code])
        return brut

    def total(self):
        """Total TTC des articles, remise comprise, en euros (2 décimales)."""
        brut = round(sum(p * q for p, q in self.lignes.values()) * (1 + TVA), 2)
        articles = round(brut * (1 - CODES.get(self.code, 0)), 2)
        return round(articles + (0 if brut >= 50 or not self.lignes else 4.90), 2)

    def total_a_payer(self):
        return self.total()
