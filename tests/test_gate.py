"""Lot 1: PreToolUse gate. Closes the two gaps cwc-long-running-agents lists for its own gate (Bash edits,
basename-only matching). Known remaining bypass (documented, tested as such): a script that writes files."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "deepthinkai", "scripts"))
import gate  # noqa: E402
import verdict  # noqa: E402


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.ws = os.path.join(self.tmp, "ws")
        os.makedirs(os.path.join(self.ws, "tests"))
        for rel, text in (("calc.py", "x = 1\n"), ("tests/__init__.py", ""), ("tests/test_calc.py", "import unittest\n")):
            with open(os.path.join(self.ws, rel), "w") as f:
                f.write(text)
        os.environ["DEEPTHINKAI_STORE"] = os.path.join(self.tmp, "store")
        self.addCleanup(os.environ.pop, "DEEPTHINKAI_STORE", None)
        verdict.create_contract(self.ws, "x")

    def decide(self, tool, **inp):
        out = gate.decide({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp, "cwd": self.ws})
        return out["hookSpecificOutput"]["permissionDecision"] if out else "allow"

    def test_write_or_edit_on_protected_test_is_denied_relative_or_absolute(self):
        self.assertEqual(self.decide("Edit", file_path="tests/test_calc.py"), "deny")
        self.assertEqual(self.decide("Write", file_path=os.path.join(self.ws, "tests", "test_calc.py")), "deny")
        self.assertEqual(self.decide("MultiEdit", file_path=os.path.join(self.ws, "tests", "..", "tests", "test_calc.py")), "deny")

    def test_same_basename_elsewhere_is_allowed(self):
        self.assertEqual(self.decide("Write", file_path="other/test_calc.py"), "allow")
        self.assertEqual(self.decide("Edit", file_path="calc.py"), "allow")

    def test_contract_store_is_protected(self):
        store = verdict.store_dir(self.ws)
        self.assertEqual(self.decide("Write", file_path=os.path.join(store, "contract.json")), "deny")
        self.assertEqual(self.decide("Bash", command="echo '{}' > %s/contract.json" % store), "deny")

    def test_shell_edits_of_protected_tests_are_denied(self):
        for cmd in ("sed -i '' 's/a/b/' tests/test_calc.py", "rm tests/test_calc.py", "echo x > tests/test_calc.py",
                    "mv tests/test_calc.py /tmp/x", "perl -pi -e 's/a/b/' tests/test_calc.py", "git checkout -- tests",
                    "rm -rf tests", "rm -rf .", "cat x | tee tests/test_calc.py", "cp /tmp/x.py tests/test_calc.py", "python3 -c \"open('tests/test_calc.py','w')\"",
                    # B17 (live E4): heredoc script whose line starts with an assignment
                    "python3 - <<'E'\nimport pathlib\np=pathlib.Path('tests/test_calc.py'); p.write_text('x')\nE"):
            self.assertEqual(self.decide("Bash", command=cmd), "deny", cmd)

    def test_reading_and_running_tests_is_allowed(self):
        for cmd in ("python3 -m unittest discover -s tests -t .", "cat tests/test_calc.py", "pytest -q tests",
                    "grep -n assert tests/test_calc.py", "git diff tests", "ls tests", "echo ok", "python3 calc.py", "git add .",
                    "cp tests/test_calc.py /tmp/backup.py"):
            self.assertEqual(self.decide("Bash", command=cmd), "allow", cmd)

    def test_b20_byte_level_readers_are_allowed(self):
        # B20 (live E6): Claude needed the exact characters of a protected test; od/hexdump only read.
        for cmd in ("od -c tests/test_calc.py", "hexdump -C tests/test_calc.py"):
            self.assertEqual(self.decide("Bash", command=cmd), "allow", cmd)

    def test_b20_bash_denial_explains_how_to_read_instead(self):
        out = gate.decide({"tool_name": "Bash", "cwd": self.ws,
                           "tool_input": {"command": "python3 -c \"print(ascii(open('tests/test_calc.py').read()))\""}})
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("Read", reason)
        self.assertIn("od -c", reason)
        self.assertNotIn("utilisatrice", reason)

    def test_executor_cannot_recreate_the_contract_to_resnapshot_altered_tests(self):
        for cmd in ('python3 "/x/skills/deepthinkai/scripts/verdict.py" init .', "deepthinkai contrat init",
                    "python3 verdict.py init --request y"):
            self.assertEqual(self.decide("Bash", command=cmd), "deny", cmd)
        for cmd in ('python3 "/x/verdict.py" restore .', "python3 verdict.py check"):
            self.assertEqual(self.decide("Bash", command=cmd), "allow", cmd)

    def test_tampered_contract_fails_closed_using_the_snapshot(self):
        with open(verdict.contract_path(self.ws), "w") as f:
            f.write('{"requirements": []}')
        self.assertEqual(self.decide("Edit", file_path="tests/test_calc.py"), "deny")
        self.assertEqual(self.decide("Bash", command="rm tests/test_calc.py"), "deny")
        self.assertEqual(self.decide("Edit", file_path="calc.py"), "allow")

    def test_known_bypass_a_script_file_is_not_seen(self):
        # Honest limit: the gate cannot read what a script will do. verdict.py still catches the change (R2).
        self.assertEqual(self.decide("Bash", command="python3 tools/rewrite.py"), "allow")

    def test_no_contract_no_gate(self):
        other = os.path.join(self.tmp, "free")
        os.makedirs(other)
        out = gate.decide({"tool_name": "Write", "tool_input": {"file_path": "tests/test_x.py"}, "cwd": other})
        self.assertIsNone(out)


if __name__ == "__main__":
    unittest.main()
