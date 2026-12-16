"""Fonctionnalités existantes : elles doivent continuer de fonctionner."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from panier import Panier  # noqa: E402


class PanierTest(unittest.TestCase):
    def test_panier_vide(self):
        self.assertEqual(Panier().total(), 0)

    def test_ajout_et_cumul(self):
        p = Panier()
        p.ajouter("stylo", 2.50, 2)
        p.ajouter("stylo", 2.50)
        self.assertEqual(p.lignes["stylo"], (2.50, 3))
        self.assertAlmostEqual(p.total(), 9.00, places=2)

    def test_retrait(self):
        p = Panier()
        p.ajouter("cahier", 4.00)
        p.retirer("cahier")
        self.assertEqual(p.total(), 0)

    def test_remise_bienvenue_sur_petit_panier(self):
        p = Panier()
        p.ajouter("carnet", 10.00, 2)
        p.appliquer_code("BIENVENUE")
        self.assertAlmostEqual(p.total(), 21.60, places=2)  # 20 HT - 10 % = 18 HT, TTC 21,60

    def test_code_inconnu_refuse(self):
        with self.assertRaises(ValueError):
            Panier().appliquer_code("GRATUIT")

    def test_quantite_invalide(self):
        with self.assertRaises(ValueError):
            Panier().ajouter("x", 1.0, 0)


if __name__ == "__main__":
    unittest.main()
