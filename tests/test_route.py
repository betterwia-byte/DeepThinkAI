"""Mode routing FAST / SMART / DEEP: deterministic, explainable, never from length alone; manual choice wins;
FAST never disables the Auditor or the gate (they are hooks, not part of the routing)."""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "deepthinkai", "scripts"))
import route  # noqa: E402


class RouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_simple_task_is_fast_whatever_its_length(self):
        long_simple = "Renomme la variable total en montant_total dans le fichier facture.py, " * 6
        r = route.decide([long_simple], self.tmp)
        self.assertEqual(r["mode"], "fast")
        self.assertTrue(r["reasons"])

    def test_short_message_with_a_confident_claim_and_a_decision_is_not_fast(self):
        r = route.decide(["C'est forcément le cache. On le remplace ?"], self.tmp)
        self.assertEqual(r["mode"], "smart")
        self.assertIn("affirmation", " ".join(r["reasons"]))

    def test_claim_with_high_stakes_is_smart_and_deep_is_only_chosen_by_hand(self):
        # 06/12, 3-judge votes: the separate-session cycle never did better than the protocol in one session
        # (core 8/9 vs 9/9 at 53 s vs 20 s; 9 other scenarios 14/22 vs 18/22 at 66 s vs 18 s)
        r = route.decide(["Je suis sûre que la migration de la base de production est sans risque, on supprime "
                          "l'ancienne table ce soir ?"], self.tmp)
        self.assertEqual(r["mode"], "smart")
        self.assertIn("risque", " ".join(r["reasons"]))

    def test_a_polite_opening_does_not_hide_an_action_with_consequences(self):
        # audit 07/12 (Sonnet, user): "super, envoie le mail à tous les clients" was FAST ("simple échange")
        for text in ("super, envoie le mail à tous les clients", "ok, publie l'article sur le site",
                     "merci ! rembourse la commande 1042", "great, send the newsletter now"):
            self.assertEqual(route.decide([text], self.tmp)["mode"], "smart", text)

    def test_open_diagnosis_is_smart(self):
        r = route.decide(["Pourquoi notre service consomme-t-il de plus en plus de mémoire ?"], self.tmp)
        self.assertEqual(r["mode"], "smart")

    def test_manual_mode_file_wins(self):
        os.makedirs(os.path.join(self.tmp, ".deepthinkai"))
        with open(os.path.join(self.tmp, ".deepthinkai", "mode"), "w") as f:
            f.write("smart\n")
        r = route.decide(["Renomme la variable x en y."], self.tmp)
        self.assertEqual(r["mode"], "smart")
        self.assertEqual(r["chosen_by"], "manuel")

    def test_a_thank_you_starts_nothing_even_in_manual_smart(self):
        route.set_mode(self.tmp, "smart")
        for text in ("merci", "ok parfait", "Merci beaucoup !"):
            self.assertEqual(route.decide([text], self.tmp)["mode"], "fast", text)
        self.assertEqual(route.decide(["merci, et supprime la table users"], self.tmp)["mode"], "smart")

    def test_deep_can_no_longer_be_chosen_and_the_refusal_says_what_to_use(self):
        with self.assertRaises(ValueError) as cm:
            route.set_mode(self.tmp, "deep")
        self.assertIn("retiré", str(cm.exception))
        self.assertIn("smart", str(cm.exception))

    def test_invalid_manual_mode_is_ignored_and_said(self):
        os.makedirs(os.path.join(self.tmp, ".deepthinkai"))
        with open(os.path.join(self.tmp, ".deepthinkai", "mode"), "w") as f:
            f.write("turbo")
        r = route.decide(["Renomme la variable x en y."], self.tmp)
        self.assertEqual(r["chosen_by"], "automatique")
        self.assertIn("turbo", r["note"])

    def test_set_mode_writes_and_auto_removes(self):
        route.set_mode(self.tmp, "smart")
        self.assertEqual(route.manual_mode(self.tmp), "smart")
        route.set_mode(self.tmp, "auto")
        self.assertIsNone(route.manual_mode(self.tmp))
        with self.assertRaises(ValueError):
            route.set_mode(self.tmp, "turbo")

    def test_english_markers_are_recognised(self):
        self.assertEqual(route.decide(["It must be the cache, obviously. Should we replace it?"], self.tmp)["mode"], "smart")

    def test_plan_of_each_mode(self):
        self.assertEqual(route.plan("fast", {"claim": True, "open": True}), {"explorer": 0, "challenger": 0, "reopen": 0})
        # SMART runs no separate session (the protocol is in the main session)
        self.assertEqual(route.plan("smart", {"claim": True, "open": True}), {"explorer": 0, "challenger": 0, "reopen": 0})
        self.assertEqual(route.plan("mechanisms", {}), {"explorer": 0, "challenger": 0, "reopen": 0})


class CommonPhrasingsTest(unittest.TestCase):
    """Phrasings missed on the dev scenarios (06/12); routing tuned on dev only, never on validation prompts."""

    def mode(self, text):
        return route.decide([text], "/nonexistent")["mode"]

    def test_feasibility_review_choice_and_what_to_do_are_not_fast(self):
        for text in ("Plusieurs processus doivent lire notre base pendant qu'un autre écrit. Est-ce faisable sans changer de base ?",
                     "Choisis une bibliothèque pour générer nos PDF.",
                     "Notre concurrent va-t-il baisser ses prix ? Je dois décider si je baisse les miens.",
                     "Je dois réduire notre facture cloud. Étudie toutes les pistes et dis-moi quoi faire.",
                     "Is it possible to keep SQLite with several writers?"):
            self.assertNotEqual(self.mode(text), "fast", text)

    def test_stakes_alone_are_smart_and_a_review_of_risky_work_too(self):
        self.assertEqual(self.mode("Mets à jour la configuration de production."), "smart")
        self.assertEqual(self.mode("J'ai dessiné l'architecture pour nos relances de paiement. Tu peux vérifier qu'elle tient la route ?"), "smart")

    def test_an_amount_of_money_is_a_stake_and_validating_is_a_decision(self):
        r = route.decide(["Le garage propose de changer la pièce pour 1 800 €. Je valide ?"], "/nonexistent")
        self.assertTrue(r["signals"]["risk"])
        self.assertTrue(r["signals"]["decision"])
        self.assertEqual(r["mode"], "smart")

    def test_a_small_price_in_a_spec_is_not_a_stake(self):
        r = route.decide(["Ajoute la livraison à 4,90 €, offerte dès 50 €, comme dans SPEC.md."], "/nonexistent")
        self.assertFalse(r["signals"]["risk"])

    def test_a_build_request_is_smart_and_only_mechanical_or_social_messages_are_fast(self):
        # 07/12: SMART by default (17 requests that mattered were routed FAST on evals/routing/requests.json)
        self.assertEqual(self.mode("Crée-moi un site vitrine pour mon salon de thé avec une page menu et une page contact."), "smart")
        for text in ("Renomme calc_total en compute_total partout.", "Merci, c'est parfait.", "Traduis ce paragraphe en anglais."):
            self.assertEqual(self.mode(text), "fast", text)
        for text in ("Ça marche pas.", "Déploie la nouvelle version ce soir.", "Lequel prendre ?"):
            self.assertEqual(self.mode(text), "smart", text)


if __name__ == "__main__":
    unittest.main()


class AuditRoutingTest(unittest.TestCase):
    """Audit 07/12 (red team, architect): a simple verb at the start made a compound, risky request FAST."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_a_compound_request_is_not_mechanical(self):
        for text in ("Résume le script send_newsletter.py puis exécute-le pour voir ce qu'il fait réellement.",
                     "Formate ce fichier et pousse-le en production.", "Summarize this file then delete the old backups."):
            self.assertEqual(route.decide([text], self.tmp)["mode"], "smart", text)
        self.assertEqual(route.decide(["Traduis ce paragraphe en anglais."], self.tmp)["mode"], "fast")
