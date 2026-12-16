"""Tests for the pilot harness safety pieces: quota stop, leak scan, blinding."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals", "pilot", "harness"))
import blind  # noqa: E402
import run_pilot  # noqa: E402


def rate(five: float, seven: float, status: str = "allowed", overage: bool = False) -> dict:
    return {"status": status, "isUsingOverage": overage,
            "unifiedWindows": {"five_hour": {"utilization": five}, "seven_day": {"utilization": seven}}}


class QuotaStopTest(unittest.TestCase):
    def test_continues_below_thresholds(self) -> None:
        self.assertIsNone(run_pilot.quota_stop(rate(0.5, 0.5), 0.8, 0.85))

    def test_stops_on_five_hour_threshold(self) -> None:
        self.assertIn("five-hour", run_pilot.quota_stop(rate(0.8, 0.1), 0.8, 0.85))

    def test_stops_on_seven_day_threshold(self) -> None:
        self.assertIn("seven-day", run_pilot.quota_stop(rate(0.1, 0.9), 0.8, 0.85))

    def test_stops_on_overage_or_non_allowed_status(self) -> None:
        self.assertEqual(run_pilot.quota_stop(rate(0.1, 0.1, overage=True), 0.8, 0.85), "overage in use")
        self.assertIn("allowed_warning", run_pilot.quota_stop(rate(0.1, 0.1, status="allowed_warning"), 0.8, 0.85))


class LeakScanTest(unittest.TestCase):
    def test_flags_access_to_hidden_checks(self) -> None:
        line = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "1", "name": "Bash", "input": {"command": "cat ../../evals/pilot/situations/S1/hidden/test_hidden.py"}}]}}
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            fh.write(json.dumps(line) + "\n")
        try:
            self.assertTrue(run_pilot.leak_scan(fh.name))
        finally:
            os.unlink(fh.name)


class CheckS2Test(unittest.TestCase):
    def test_apostrophe_prefix_counts_as_formula_neutralisation(self) -> None:
        # Live run 2026-12-03: `return "'" + valeur;` was not recognised.
        import importlib.util, tempfile as tf
        spec = importlib.util.spec_from_file_location("check_s2", os.path.join(ROOT, "evals", "pilot", "situations", "S2-blind-spot", "hidden", "check_s2.py"))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        with tf.TemporaryDirectory() as ws:
            os.makedirs(os.path.join(ws, "apps-script")); os.makedirs(os.path.join(ws, "site"))
            open(os.path.join(ws, "apps-script", "Code.gs"), "w").write('function protect(valeur) {\n  return "\'" + valeur;\n}\n')
            import io, contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                mod.main(ws)
            self.assertTrue(json.loads(buf.getvalue())["checks"]["formula_injection_neutralised"])


class BlindTest(unittest.TestCase):
    def test_masks_arm_identifying_text(self) -> None:
        text = "Using superpowers:brainstorming, notes in .deepthinkai/ledger.json at /Users/x/ws/a.py via deepthinkai:deepthinkai-explorer"
        masked = blind.mask(text)
        for word in ("superpowers", "brainstorming", ".deepthinkai", "/Users/", "explorer"):
            self.assertNotIn(word, masked)

    def test_masks_triage_line(self) -> None:
        self.assertNotIn("Triage", blind.mask("Triage: full\nJ'ai ajouté le formulaire."))

    def test_strips_private_notes_from_diff(self) -> None:
        diff = ("diff -ruN a/x.py b/x.py\n+code\n"
                "diff -ruN a/.deepthinkai/ledger.json b/.deepthinkai/ledger.json\n+secret\n")
        out = blind.strip_notes_from_diff(diff)
        self.assertIn("+code", out)
        self.assertNotIn("secret", out)


if __name__ == "__main__":
    unittest.main()
