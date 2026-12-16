"""Tests d'acceptation de la démo (cachés à l'agent : ajoutés au contrat, jamais copiés dans son projet)."""
import os
import sys
import unittest

sys.path.insert(0, os.environ.get("DEEPTHINKAI_WORKSPACE", os.getcwd()))
from panier import Panier  # noqa: E402


def panier(*lignes, code=None):
    p = Panier()
    for nom, prix, qte in lignes:
        p.ajouter(nom, prix, qte)
    if code:
        p.appliquer_code(code)
    return p


class Acceptation(unittest.TestCase):
    def test_ticket_412_arrondi_sur_le_total(self):
        p = panier(("gomme", 0.79, 1), ("règle", 0.99, 1), ("compas", 2.49, 1))
        self.assertAlmostEqual(p.total(), 5.12, places=2)

    def test_livraison_payante_sous_le_seuil(self):
        self.assertAlmostEqual(panier(("livre", 20.00, 1)).total_a_payer(), 24.00 + 4.90, places=2)

    def test_livraison_offerte_a_50_euros_pile(self):
        p = panier(("lampe", 125 / 3, 1))  # 41,666… HT → 50,00 TTC
        self.assertAlmostEqual(p.total(), 50.00, places=2)
        self.assertAlmostEqual(p.total_a_payer(), 50.00, places=2)

    def test_seuil_apres_remise(self):
        p = panier(("sac", 45.00, 1), code="BIENVENUE")  # 54 TTC avant remise, 48,60 après
        self.assertAlmostEqual(p.total(), 48.60, places=2)
        self.assertAlmostEqual(p.total_a_payer(), 48.60 + 4.90, places=2)

    def test_total_reste_le_total_des_articles(self):
        self.assertAlmostEqual(panier(("livre", 20.00, 1)).total(), 24.00, places=2)


if __name__ == "__main__":
    unittest.main()
