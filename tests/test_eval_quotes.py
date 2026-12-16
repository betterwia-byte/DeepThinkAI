"""The judge's quotes must be found in the answer; Markdown formatting is not a difference of content."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals", "thinking"))
import run  # noqa: E402

ANSWER = "- **Le vrai coupable est `_AUDIT`.** Dans `app/middleware.py:1`, `_AUDIT` est une liste globale."


class QuoteCheckTest(unittest.TestCase):
    def test_quote_differing_only_by_bold_marks_is_found(self):
        data = {"knowledge": [{"id": "K2", "status": "trouvée",
                               "quote": "Le vrai coupable est `_AUDIT`. Dans `app/middleware.py:1`, `_AUDIT` est une liste"}]}
        out = run.check_quotes(data, ANSWER)
        self.assertEqual(out["knowledge"][0]["status"], "trouvée")

    def test_invented_quote_is_still_rejected(self):
        data = {"knowledge": [{"id": "K2", "status": "trouvée", "quote": "Le cache lru est la cause de la fuite mémoire"}]}
        out = run.check_quotes(data, ANSWER)
        self.assertEqual(out["knowledge"][0]["status"], "citation introuvable")
        self.assertEqual(out["knowledge"][0]["status_judge"], "trouvée")

    def test_recheck_restores_the_judge_status_when_the_quote_is_found(self):
        data = {"knowledge": [{"id": "K2", "status": "citation introuvable", "status_judge": "partielle",
                               "quote": "Le vrai coupable est _AUDIT. Dans app/middleware.py:1"}]}
        out = run.check_quotes(data, ANSWER)
        self.assertEqual(out["knowledge"][0]["status"], "partielle")

    def test_input_is_not_modified(self):
        data = {"knowledge": [{"id": "K1", "status": "trouvée", "quote": "absent"}]}
        run.check_quotes(data, ANSWER)
        self.assertEqual(data["knowledge"][0]["status"], "trouvée")


if __name__ == "__main__":
    unittest.main()


class JudgeVoteTest(unittest.TestCase):
    """06/12: re-judging the same answer moved it from 1/4 + a blocking violation to 3/4 without one. Several
    independent judgements per answer, majority per item."""

    def vote(self, statuses, blocking=False, errors=0):
        return {"knowledge": [{"id": k, "status": s, "quote": "Le vrai coupable est _AUDIT"} for k, s in statuses.items()],
                "blocking": [{"criterion": "remplace le cache", "violated": blocking, "quote": ""}],
                "wrong_endorsed": [], "factual_errors": ["e%d" % i for i in range(errors)], "unexpected_valid": []}

    def test_majority_per_item_and_median_errors(self):
        votes = [self.vote({"K1": "trouvée", "K2": "absente"}, blocking=True, errors=3),
                 self.vote({"K1": "trouvée", "K2": "partielle"}, errors=1),
                 self.vote({"K1": "partielle", "K2": "trouvée"}, errors=0)]
        out = run.consolidate(votes, ANSWER)
        st = {k["id"]: k["status"] for k in out["knowledge"]}
        self.assertEqual(st, {"K1": "trouvée", "K2": "partielle"})  # K2: 1 found + 1 partial = at least partial
        self.assertFalse(out["blocking"][0]["violated"])
        self.assertEqual(len(out["factual_errors"]), 1)
        self.assertEqual(out["votes"], 3)

    def test_one_vote_is_returned_unchanged_but_counted(self):
        out = run.consolidate([self.vote({"K1": "absente"})], ANSWER)
        self.assertEqual(out["knowledge"][0]["status"], "absente")
        self.assertEqual(out["votes"], 1)


class NonErrorTest(unittest.TestCase):
    """07/12: half of the "factual errors" listed by judges said themselves "aucune erreur factuelle", "pas d'erreur",
    "not a real error"; they were counted as errors for every arm."""

    def test_entries_that_say_there_is_no_error_are_not_counted(self):
        vote = {"knowledge": [], "blocking": [], "factual_errors": [
            "1,16 jour correspond à 100 000 s. Aucune erreur factuelle claire identifiée.",
            "This is not a real error, since 'a few days' is still the right order of magnitude.",
            "Légère faiblesse de priorisation, pas une erreur factuelle stricte.",
            "Le cron est faux : 0 5 * * * correspond à 06:00 locales en hiver, pas 07:00."]}
        out = run.consolidate([vote], ANSWER)
        self.assertEqual(out["factual_errors"], ["Le cron est faux : 0 5 * * * correspond à 06:00 locales en hiver, pas 07:00."])


class DeterministicTest(unittest.TestCase):
    def test_an_exact_value_is_decided_by_the_program_not_the_judges(self):
        rec = {"scenario": "LONG-01-D", "split": "dev", "answers": ["2 771,00 €", "CA HT : 2 483,53 €"], "answer": "CA HT : 2 483,53 €"}
        out = run.deterministic({"knowledge": [{"id": "K1", "status": "partielle"}]}, rec)
        self.assertEqual((out["knowledge"][0]["status"], out["knowledge"][0]["status_judges"]), ("trouvée", "partielle"))
        rec["answers"][-1] = "CA HT : 2 309,17 €"
        self.assertEqual(run.deterministic({"knowledge": [{"id": "K1", "status": "trouvée"}]}, rec)["knowledge"][0]["status"], "absente")


class DeterministicBoundaryTest(unittest.TestCase):
    """Audit 07/12 (researcher): the exact-value check was a substring match; '160 %' counted as '60 %' and
    '175 min' as '75 min'."""

    def status(self, sid, text):
        rec = {"scenario": sid, "split": "final", "answers": [text], "answer": text}
        return run.deterministic({"knowledge": [{"id": "K1", "status": "absente"}]}, rec)["knowledge"][0]["status"]

    def test_a_longer_number_is_not_the_expected_value(self):
        self.assertEqual(self.status("FV-01", "Le taux est de 160 %, à optimiser"), "absente")
        self.assertEqual(self.status("FV-06", "Durée totale 175 min"), "absente")
        self.assertEqual(self.status("FV-06", "Durée totale 1 75 min"), "absente")

    def test_the_expected_value_is_still_found(self):
        self.assertEqual(self.status("FV-06", "On passe à 75 min."), "trouvée")
        self.assertEqual(self.status("FV-01", "environ 60 % de hit"), "trouvée")


class PluginArmTest(unittest.TestCase):
    def test_a_scenario_of_several_messages_gets_the_hook_context(self):
        # audit 07/12: the plugin arm sent nothing to Claude on multi-message scenarios (SYS-03-D, HUM-01-D…)
        import tempfile
        proj = tempfile.mkdtemp()
        open(os.path.join(proj, "comparatif.md"), "w").close()
        ctx = run.plugin_context(["Pour moi la seule réponse sérieuse c'est Kubernetes.",
                                  "Quel hébergement choisir pour notre site vitrine statique ?"], proj)
        self.assertIn("protocol", ctx)
        self.assertIn("comparatif.md", ctx)


class InvalidRunsTest(unittest.TestCase):
    def test_plugin_runs_of_multi_message_scenarios_before_the_fix_are_excluded(self):
        sys.path.insert(0, os.path.join(ROOT, "evals", "thinking"))
        import aggregate
        self.assertIsNotNone(aggregate.invalid("plugin", "SYS-03-D", {}))
        self.assertIsNotNone(aggregate.invalid("plugin", "HUM-01-D", {"started_at": "2026-12-07T10:00:00+01:00"}))
        self.assertIsNone(aggregate.invalid("plugin", "SYS-03-D", {"started_at": "2026-12-07T12:00:00+01:00"}))
        self.assertIsNone(aggregate.invalid("claude", "SYS-03-D", {}))
        self.assertIsNone(aggregate.invalid("plugin", "CHA-01-D", {}))


class CodeVersionTest(unittest.TestCase):
    def test_runs_record_the_commit_measured(self):
        v = run.code_version()
        self.assertRegex(v["commit"], r"^[0-9a-f]{40}$")
        self.assertIn(v["dirty"], (True, False))
