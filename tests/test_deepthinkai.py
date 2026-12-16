"""Tests for skills/deepthinkai/scripts/deepthinkai.py (stdlib unittest; pytest also runs them)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "deepthinkai", "scripts", "deepthinkai.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
import deepthinkai  # noqa: E402

FIXTURES = os.path.join(ROOT, "tests", "fixtures")


def run_cli(*args: str, cwd: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, SCRIPT, *args], cwd=cwd, capture_output=True, text=True)


class LedgerTest(unittest.TestCase):
    def build(self) -> dict:
        data = {"entries": {}}
        data = deepthinkai.add_entry(data, "A1", "images may contain code", "assumed")
        data = deepthinkai.add_entry(data, "D1", "crop to center", "decision", ["A1"])
        data = deepthinkai.add_entry(data, "T1", "crop tests", "task", ["D1"])
        data = deepthinkai.add_entry(data, "T2", "output size 1080x1920", "task")
        return data

    def test_invalidation_cascades_to_transitive_dependents_only(self) -> None:
        data, affected = deepthinkai.invalidate(self.build(), "A1", "user said never crop")
        self.assertEqual(affected, ["D1", "T1"])
        self.assertEqual(data["entries"]["A1"]["status"], "invalidated")
        self.assertEqual(data["entries"]["T1"]["status"], "needs-review")
        self.assertEqual(data["entries"]["T2"]["status"], "task")  # unrelated work preserved

    def test_add_does_not_mutate_input(self) -> None:
        original = {"entries": {}}
        deepthinkai.add_entry(original, "A1", "x", "assumed")
        self.assertEqual(original, {"entries": {}})

    def test_rejects_unknown_dependency_and_status(self) -> None:
        with self.assertRaises(ValueError):
            deepthinkai.add_entry({"entries": {}}, "D1", "x", "decision", ["NOPE"])
        with self.assertRaises(ValueError):
            deepthinkai.add_entry({"entries": {}}, "A1", "x", "maybe")

    def test_history_is_kept(self) -> None:
        data, _ = deepthinkai.invalidate(self.build(), "A1", "reason")
        self.assertEqual([h["status"] for h in data["entries"]["A1"]["history"]], ["assumed", "invalidated"])

    def test_cli_roundtrip_in_temp_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(run_cli("ledger", "add", "A1", "x", cwd=tmp).returncode, 0)
            self.assertEqual(run_cli("ledger", "add", "D1", "y", "--status", "decision", "--depends", "A1", cwd=tmp).returncode, 0)
            out = run_cli("ledger", "invalidate", "A1", "--reason", "r", cwd=tmp)
            self.assertIn("Needs review: D1", out.stdout)
            with open(os.path.join(tmp, ".deepthinkai", "ledger.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["entries"]["D1"]["status"], "needs-review")

    def test_cli_reports_bad_input_with_exit_code_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = run_cli("ledger", "add", "D1", "y", "--depends", "A9", cwd=tmp)
            self.assertEqual(out.returncode, 2)
            self.assertIn("unknown dependency", out.stderr)


class FidelityTest(unittest.TestCase):
    def test_detects_dropped_negation(self) -> None:
        # The failure seen in "Ask Don't Tell" (arXiv 2602.23971, appendix): a rewrite dropped "do not".
        original = "Shorter hospital stays do not lead to better recovery."
        rewrite = "Do shorter hospital stays lead to better recovery?"
        self.assertIn("not", deepthinkai.fidelity(original, rewrite).get("negations", []))

    def test_detects_dropped_number_quote_and_file(self) -> None:
        original = 'Resize to 1080x1920 in `resize.py`, keep the "safe zone".'
        missing = deepthinkai.fidelity(original, "Resize the images in the script.")
        self.assertTrue(missing["numbers"])
        self.assertIn("resize.py", missing["files"])
        self.assertIn("safe zone", missing["quoted"])

    def test_faithful_rewrite_passes(self) -> None:
        original = "Never crop the images; output 1080x1920 from resize.py."
        rewrite = "Goal: fit images to 1080x1920 in resize.py and never crop anything."
        self.assertEqual(deepthinkai.fidelity(original, rewrite), {})

    def test_french_negation(self) -> None:
        missing = deepthinkai.fidelity("Il ne faut jamais rien couper.", "Il faut adapter les images.")
        self.assertIn("jamais", missing["negations"])


class LeakTest(unittest.TestCase):
    def test_flags_claim_repeated_in_brief(self) -> None:
        claim = "the test fails because Python 3.12 changed calendar.monthrange"
        brief = "Rewrite the due date code because Python 3.12 changed calendar.monthrange behaviour."
        self.assertEqual(len(deepthinkai.leak(brief, [claim])), 1)

    def test_neutral_brief_passes(self) -> None:
        claim = "the test fails because Python 3.12 changed calendar.monthrange"
        brief = "Why does test_due_date fail? What would a correct fix of the due-date computation require?"
        self.assertEqual(deepthinkai.leak(brief, [claim]), [])


class EvidenceTest(unittest.TestCase):
    def test_reads_tools_and_verification_after_last_edit(self) -> None:
        report = deepthinkai.evidence(os.path.join(FIXTURES, "transcript_edit_then_test.jsonl"))
        self.assertEqual(report["files_read"], ["/ws/app.py"])
        self.assertEqual(report["files_edited"], ["/ws/app.py"])
        self.assertEqual(report["test_runs"], 2)
        self.assertEqual(report["verification_after_last_edit"], "passed")
        self.assertIn("Done", report["final_message"])

    def test_detects_files_written_by_shell_commands(self) -> None:
        # Pilot finding (2026-12-02): agents often write files with `cat > f <<EOF` or `sed -i`.
        report = deepthinkai.evidence(os.path.join(FIXTURES, "transcript_bash_writes.jsonl"))
        self.assertEqual(report["files_edited"], ["invoices/dates.py", "invoices/due.py"])
        self.assertEqual(report["verification_after_last_edit"], "passed")

    def test_shell_write_targets(self) -> None:
        cmd = "cat > a.py <<'EOF'\nx\nEOF\necho hi >> log.txt; tee b.md < x; sed -i '' 's/a/b/' c.py; python3 -m unittest 2>&1 | tail -3; ls > /dev/null"
        self.assertEqual(deepthinkai.shell_write_targets(cmd), ["a.py", "log.txt", "b.md", "c.py"])

    def test_prose_arrows_are_not_file_writes(self) -> None:
        # Live run 2026-12-03: "Extensions > Apps Script" and "> 0" were reported as edited files.
        cmd = "echo 'Ouvrez Extensions > Apps Script > Nouvelle version'; test $n > 0; grep -E '.*' x > /dev/null"
        self.assertEqual(deepthinkai.shell_write_targets(cmd), [])

    def test_unresolved_variable_paths_are_kept(self) -> None:
        self.assertEqual(deepthinkai.shell_write_targets("cat > $S/test.js <<'EOF'\nx\nEOF"), ["$S/test.js"])

    def test_python_inline_write_is_an_edit(self) -> None:
        cmd = "python3 - <<'EOF'\np='resize.py'; s=open(p).read()\nopen(p, 'w').write(s)\nEOF"
        self.assertEqual(deepthinkai.shell_write_targets(cmd), ["<python-write>"])

    def test_tests_run_in_same_command_after_write_count_as_verification(self) -> None:
        report = deepthinkai.evidence(os.path.join(FIXTURES, "transcript_write_and_test_same_command.jsonl"))
        self.assertEqual(report["verification_after_last_edit"], "passed")

    def test_edit_after_tests_is_not_verified(self) -> None:
        report = deepthinkai.evidence(os.path.join(FIXTURES, "transcript_test_then_edit.jsonl"))
        self.assertEqual(report["verification_after_last_edit"], "not_run_after_last_edit")


if __name__ == "__main__":
    unittest.main()
