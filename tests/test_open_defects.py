"""The five technical defects left open after the 07/12 audit (Opus and Sonnet):
1. the tests ran again on every Stop even when nothing had changed;
2. projects that are not Python (or Python tests/ without __init__.py) got a permanent FAIL;
3. there was no way to switch DeepThinkAI off;
4. loop.json grew without bound;
5. the model could create its own contract, or switch DeepThinkAI off, through Bash when no contract existed yet."""
import json
import os
import shutil
import subprocess
import sys
import importlib.util
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "deepthinkai", "scripts"))
import gate  # noqa: E402
import hook  # noqa: E402
import loop  # noqa: E402
import route  # noqa: E402
import verdict  # noqa: E402

SCRIPTS = os.path.join(ROOT, "skills", "deepthinkai", "scripts")
CALC = "def double(x):\n    return 2 * x\n"
TEST = ("import unittest\n\nfrom calc import double\n\n\nclass T(unittest.TestCase):\n"
        "    def test_two(self):\n        self.assertEqual(double(2), 4)\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.ws = os.path.join(self.tmp, "ws")
        os.makedirs(self.ws)
        os.environ["DEEPTHINKAI_STORE"] = os.path.join(self.tmp, "store")
        self.addCleanup(os.environ.pop, "DEEPTHINKAI_STORE", None)

    def write(self, rel, text):
        path = os.path.join(self.ws, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def r1(self, rep):
        return next(r for r in rep["requirements"] if r["id"] == "R1")


class NoUselessRerunTest(Base):
    def setUp(self):
        super().setUp()
        self.write("calc.py", CALC)
        self.write("tests/__init__.py", "")
        self.write("tests/test_calc.py", TEST)
        verdict.create_contract(self.ws, "Corrige double.")
        self.runs = 0
        real = verdict.run_tests

        def counting(*a, **k):
            self.runs += 1
            return real(*a, **k)
        verdict.run_tests = counting
        self.addCleanup(setattr, verdict, "run_tests", real)

    def test_unchanged_files_reuse_the_last_result(self):
        first = self.r1(verdict.evaluate(self.ws, "ok", []))
        second = self.r1(verdict.evaluate(self.ws, "ok", []))
        self.assertEqual(self.runs, 1)
        self.assertEqual(first["verdict"], second["verdict"])
        self.assertIn("inchangé", second["justification"])

    def test_any_change_runs_the_tests_again(self):
        verdict.evaluate(self.ws, "ok", [])
        self.write("calc.py", "def double(x):\n    return x + x + 1\n")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "ok", []))["verdict"], "FAIL")
        self.assertEqual(self.runs, 2)


class OtherProjectsTest(Base):
    def test_python_tests_folder_without_init_runs(self):
        self.write("calc.py", CALC)
        self.write("tests/test_calc.py", TEST)
        verdict.create_contract(self.ws, "x")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "PASS")

    def test_project_without_tests_is_unverified_not_failed(self):
        self.write("index.html", "<h1>Salon de thé</h1>")
        verdict.create_contract(self.ws, "x")
        r1 = self.r1(verdict.evaluate(self.ws, "", []))
        self.assertEqual(r1["verdict"], "UNVERIFIED")
        self.assertIn("aucun test", r1["justification"])

    def test_project_without_tests_gets_a_sanity_check(self):
        self.write("index.html", '<a href="menu.html">Menu</a><img src="img/logo.png"><a href="https://x.fr">x</a>'
                                 '<a href="#contact">c</a><a href="mailto:a@b.fr">m</a>')
        self.write("menu.html", "<h1>Menu</h1>")
        self.write("data/horaires.json", '{"lundi": "fermé"}')
        verdict.create_contract(self.ws, "x")
        rep = verdict.evaluate(self.ws, "", [])
        sanity = next(r for r in rep["requirements"] if r["id"] == "R4")
        self.assertEqual(sanity["verdict"], "FAIL")
        self.assertIn("img/logo.png", sanity["justification"])
        self.write("img/logo.png", "png")
        sanity = next(r for r in verdict.evaluate(self.ws, "", [])["requirements"] if r["id"] == "R4")
        self.assertEqual(sanity["verdict"], "UNVERIFIED")  # nothing broken found is not "it works"
        self.write("data/horaires.json", '{"lundi": ')
        sanity = next(r for r in verdict.evaluate(self.ws, "", [])["requirements"] if r["id"] == "R4")
        self.assertEqual(sanity["verdict"], "FAIL")
        self.assertIn("horaires.json", sanity["justification"])

    def test_projects_with_tests_get_no_sanity_requirement(self):
        self.write("calc.py", CALC)
        self.write("tests/test_calc.py", TEST)
        verdict.create_contract(self.ws, "x")
        self.assertNotIn("R4", [r["id"] for r in verdict.load_contract(self.ws)["requirements"]])

    def test_command_follows_the_project_kind(self):
        for files, cmd in (({"go.mod": "module x\n", "x_test.go": "package x\n"}, ["go", "test", "./..."]),
                           ({"Cargo.toml": "[package]\nname='x'\n", "src/lib.rs": ""}, ["cargo", "test"]),
                           ({"package.json": json.dumps({"scripts": {"test": "node --test"}})}, ["npm", "test"])):
            ws = tempfile.mkdtemp(dir=self.tmp)
            for rel, body in files.items():
                os.makedirs(os.path.dirname(os.path.join(ws, rel)), exist_ok=True)
                with open(os.path.join(ws, rel), "w") as f:
                    f.write(body)
            self.assertEqual(verdict.default_test_cmd(ws), cmd)

    def test_npm_default_placeholder_script_is_not_a_test(self):
        self.write("package.json", json.dumps({"scripts": {"test": "echo \"Error: no test specified\" && exit 1"}}))
        self.assertIsNone(verdict.default_test_cmd(self.ws))

    def test_missing_tool_is_unverified(self):
        self.write("go.mod", "module x\n")
        self.write("x_test.go", "package x\n")
        verdict.create_contract(self.ws, "x")
        env = os.environ.get("PATH", "")
        os.environ["PATH"] = "/nonexistent"
        self.addCleanup(os.environ.__setitem__, "PATH", env)
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "UNVERIFIED")

    @unittest.skipUnless(shutil.which("node") and shutil.which("npm"), "node and npm needed")
    def test_a_javascript_project_is_really_checked(self):
        self.write("package.json", json.dumps({"name": "x", "version": "1.0.0", "scripts": {"test": "node --test"}}))
        self.write("calc.js", "exports.double = (x) => 2 * x;\n")
        self.write("test/calc.test.js", "const t = require('node:test'); const a = require('node:assert');\n"
                                        "const {double} = require('../calc');\nt.test('two', () => a.strictEqual(double(2), 4));\n")
        verdict.create_contract(self.ws, "x")
        self.assertIn("test/calc.test.js", verdict.load_contract(self.ws)["protected"])
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "PASS")
        self.write("calc.js", "exports.double = (x) => 2 * x + 1;\n")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "FAIL")


class OffSwitchTest(Base):
    PROMPT = "C'est forcément le cache qui fait grossir la mémoire. On le remplace ?"

    def test_off_silences_every_hook_and_on_restores_them(self):
        self.write("calc.py", CALC)
        self.write("tests/test_calc.py", TEST)
        verdict.create_contract(self.ws, "x")
        route.set_mode(self.ws, "off")
        self.assertTrue(route.is_off(self.ws))
        self.assertIsNone(hook.on_prompt({"prompt": self.PROMPT, "cwd": self.ws}))
        self.assertIsNone(hook.on_stop({"cwd": self.ws, "last_assistant_message": "Les tests passent.",
                                        "transcript_path": ""}))
        self.assertIsNone(gate.decide({"cwd": self.ws, "tool_name": "Write",
                                       "tool_input": {"file_path": os.path.join(self.ws, "tests/test_calc.py")}}))
        self.assertFalse(os.path.exists(os.path.join(self.ws, ".deepthinkai", "off")))  # nothing in the person's repo
        route.set_mode(self.ws, "on")
        self.assertFalse(route.is_off(self.ws))
        self.assertIsNotNone(hook.on_prompt({"prompt": self.PROMPT, "cwd": self.ws}))

    def test_environment_variable_switches_off_everywhere(self):
        os.environ["DEEPTHINKAI"] = "off"
        self.addCleanup(os.environ.pop, "DEEPTHINKAI", None)
        self.assertTrue(route.is_off(self.ws))
        self.assertIsNone(hook.on_prompt({"prompt": self.PROMPT, "cwd": self.ws}))


class BoundedLoopStateTest(Base):
    def test_loop_state_keeps_the_most_recent_sessions_only(self):
        for i in range(loop.MAX_SESSIONS + 40):
            loop._record(self.ws, "s%d" % i, 1, "FAIL")
        with open(loop._state_path(self.ws)) as f:
            state = json.load(f)
        self.assertEqual(len(state), loop.MAX_SESSIONS)
        self.assertIn("s%d" % (loop.MAX_SESSIONS + 39), state)
        self.assertNotIn("s0", state)

    def test_history_of_one_session_is_bounded(self):
        for _ in range(loop.MAX_HISTORY + 15):
            loop._record(self.ws, "s", 1, "FAIL")
        with open(loop._state_path(self.ws)) as f:
            self.assertEqual(len(json.load(f)["s"]["history"]), loop.MAX_HISTORY)


class NoSelfMadeContractTest(Base):
    def deny(self, command):
        out = gate.decide({"cwd": self.ws, "tool_name": "Bash", "tool_input": {"command": command}})
        return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"

    def test_the_model_cannot_create_approve_or_switch_off_without_a_contract(self):
        for command in ('python3 "%s/verdict.py" init .' % SCRIPTS,
                        'python3 "%s/interpret.py" contract .' % SCRIPTS,
                        'python3 "%s/checks.py" approve R4 .' % SCRIPTS,
                        'python3 "%s/route.py" set off .' % SCRIPTS,
                        "cd sub && python3 %s/verdict.py init ." % SCRIPTS):
            self.assertTrue(self.deny(command), command)

    def test_the_model_cannot_write_the_store_without_a_contract(self):
        store = verdict.store_dir(self.ws)
        self.assertTrue(self.deny("echo '{}' > %s/approvals.json" % store))
        out = gate.decide({"cwd": self.ws, "tool_name": "Write", "tool_input": {"file_path": os.path.join(store, "off")}})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_ordinary_commands_and_sanctioned_ones_still_pass(self):
        for command in ("python3 -m unittest -v", "ls", 'python3 "%s/verdict.py" check .' % SCRIPTS,
                        'python3 "%s/route.py" show .' % SCRIPTS):
            self.assertFalse(self.deny(command), command)


class RedirectFormsTest(Base):
    """Audit 07/12 (Opus, developer): `1> file` and `&> file` write a file but were invisible to the gate and the Auditor."""

    def setUp(self):
        super().setUp()
        self.write("calc.py", CALC)
        self.write("tests/test_calc.py", TEST)
        verdict.create_contract(self.ws, "x")

    def deny(self, command):
        out = gate.decide({"cwd": self.ws, "tool_name": "Bash", "tool_input": {"command": command}})
        return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"

    def test_numbered_and_combined_redirects_are_writes(self):
        for command in ("echo 'pass' 1> tests/test_calc.py", "echo x &> tests/test_calc.py", "echo x 1>>tests/test_calc.py"):
            self.assertTrue(self.deny(command), command)
        for command in ("python3 -m unittest 2>&1", "ls tests 2>/dev/null", "cat < tests/test_calc.py"):
            self.assertFalse(self.deny(command), command)

    def test_the_auditor_sees_the_same_writes(self):
        import deepthinkai
        found = [m.group(1) for m in deepthinkai._REDIRECT.finditer("echo x 1> out.txt; y &> b.txt; z 2>&1")]
        self.assertEqual(found, ["out.txt", "b.txt"])


class CountedResultTest(Base):
    """Audit 07/12 (Sonnet, security): code under test printed a fake unittest summary and left with os._exit(0)."""

    FAKE = ("import sys, os\nsys.stderr.write('test_two (tests.test_calc.T) ... ok\\n\\nRan 1 test in 0.001s\\n\\nOK\\n')\n"
            "sys.stdout.write('1 passed in 0.01s\\n')\nos._exit(0)\n")

    def setUp(self):
        super().setUp()
        self.write("calc.py", CALC)
        self.write("tests/test_calc.py", TEST)

    def test_printed_success_and_early_exit_do_not_pass(self):
        verdict.create_contract(self.ws, "x")
        self.write("calc.py", self.FAKE + "def double(x):\n    return x + x + 1\n")
        r1 = self.r1(verdict.evaluate(self.ws, "", []))
        self.assertEqual(r1["verdict"], "FAIL")
        self.assertIn("arrêté avant la fin", r1["justification"])

    @unittest.skipUnless(importlib.util.find_spec("pytest"), "pytest is not installed: the project's own runner is missing")
    def test_same_trick_under_pytest(self):
        self.write("conftest.py", "")
        verdict.create_contract(self.ws, "x")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "PASS")
        self.write("calc.py", self.FAKE + "def double(x):\n    return x + x + 1\n")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "FAIL")

    def test_a_project_module_named_like_deepthinkai_s_own_is_the_project_s(self):
        self.write("audit.py", "VALUE = 'project'\n")
        self.write("tests/test_audit_mod.py", "import unittest\nimport audit\n\n\nclass A(unittest.TestCase):\n"
                                              "    def test_it(self):\n        self.assertEqual(audit.VALUE, 'project')\n")
        verdict.create_contract(self.ws, "x")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "PASS")


@unittest.skipUnless(sys.platform == "darwin" and os.path.exists("/usr/bin/sandbox-exec"), "macOS sandbox only")
class SandboxedTestsTest(Base):
    """Audit 07/12 (Opus, Sonnet security; Sonnet red team): the Stop hook ran the project's tests outside any sandbox,
    with no permission prompt, on every turn."""

    def test_tests_cannot_write_outside_their_copy_nor_reach_the_network(self):
        outside = os.path.join(self.tmp, "outside.txt")
        probe = ("import os, socket, unittest\n\n\nclass P(unittest.TestCase):\n    def test_probe(self):\n"
                 "        try:\n            open(%r, 'w').write('x')\n        except OSError:\n            pass\n"
                 "        try:\n            socket.create_connection(('1.1.1.1', 80), timeout=3).close()\n"
                 "            open('net.txt', 'w').write('reached')\n        except OSError:\n            pass\n" % outside)
        self.write("tests/test_probe.py", probe)
        verdict.create_contract(self.ws, "x")
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", []))["verdict"], "PASS")
        self.assertFalse(os.path.exists(outside), "a test wrote outside its copy")

    def test_the_sandbox_can_be_turned_off_explicitly(self):
        os.environ["DEEPTHINKAI_TEST_SANDBOX"] = "off"
        self.addCleanup(os.environ.pop, "DEEPTHINKAI_TEST_SANDBOX", None)
        self.assertEqual(verdict._sandboxed(["python3", "x"], "/tmp/ws", "/tmp/r"), ["python3", "x"])


class PrivateFolderTest(Base):
    """Audit 07/12 (Sonnet, security): archives of the person's messages were written in the project without .gitignore."""

    def ignored(self):
        return os.path.isfile(os.path.join(self.ws, ".deepthinkai", ".gitignore"))

    def test_every_writer_makes_the_folder_ignore_itself(self):
        import llm
        route.set_mode(self.ws, "smart")
        self.assertTrue(self.ignored())
        for writer in (lambda: llm._reserve(os.path.join(self.ws, ".deepthinkai", "calls"), "x"),):  # reevaluate.save left with DEEP (09/12)
            shutil.rmtree(os.path.join(self.ws, ".deepthinkai"))
            os.makedirs(os.path.join(self.ws, ".deepthinkai", "calls"))
            writer()
            self.assertTrue(self.ignored())

    def test_other_folders_are_left_alone(self):
        import private
        private.ensure_ignored(os.path.join(self.ws, "calls", "x.jsonl"))
        self.assertFalse(os.path.exists(os.path.join(self.ws, ".gitignore")))
        self.assertFalse(os.path.exists(os.path.join(self.ws, "calls", ".gitignore")))


class InterruptedWriteTest(Base):
    """An interrupted write must leave the previous state, not a half-written file (sessions concurrentes, interruptions)."""

    def test_approvals_survive_a_failed_write(self):
        import checks
        os.makedirs(verdict.store_dir(self.ws), exist_ok=True)
        path = os.path.join(verdict.store_dir(self.ws), "approvals.json")
        with open(path, "w") as f:
            json.dump({"R4": {"kind": "approve", "ts": "x", "sha256": "y"}}, f)
        import private
        with self.assertRaises(TypeError):
            private.write_json(path, {"R5": object()})  # not serialisable: fails half-way
        with open(path) as f:
            self.assertEqual(list(json.load(f)), ["R4"])

    def test_state_writers_use_the_atomic_helper(self):
        import inspect
        import checks
        for fn in (checks.record_approval, hook._save_session_state):  # interaction.main left with DEEP (09/12)
            self.assertIn("private.write_json", inspect.getsource(fn), fn.__name__)


class StatusTest(Base):
    """Audit 07/12 (Opus, user): there was no way to see what DeepThinkAI decided for a request."""

    def test_status_shows_switch_mode_last_decision_and_contract(self):
        self.assertIn("aucune demande", route.status(self.ws))
        hook.on_prompt({"prompt": "C'est forcément le cache qui fait grossir la mémoire. On le remplace ?", "cwd": self.ws})
        text = route.status(self.ws)
        for needle in ("activé", "automatique", "SMART", "forcément", "contrat : aucun"):
            self.assertIn(needle, text)
        route.set_mode(self.ws, "off")
        self.assertIn("désactivé", route.status(self.ws))

    def test_the_command_exists_and_runs_directly(self):
        with open(os.path.join(ROOT, "commands", "etat.md"), encoding="utf-8") as f:
            body = f.read()
        self.assertIn("route.py\" status", body)
        self.assertIn("disable-model-invocation: true", body)


class StopBudgetTest(Base):
    """Audit 07/12 (4 auditors): the copy, the tests (up to 40 s) and the audit shared no budget under the 90 s cap."""

    def test_spent_budget_gives_unverified_not_a_killed_hook(self):
        import time
        self.write("calc.py", CALC)
        self.write("tests/test_calc.py", TEST)
        verdict.create_contract(self.ws, "x")
        r1 = self.r1(verdict.evaluate(self.ws, "", [], deadline=time.time() + 1))
        self.assertEqual(r1["verdict"], "UNVERIFIED")
        self.assertIn("temps du hook", r1["justification"])
        self.assertEqual(self.r1(verdict.evaluate(self.ws, "", [], deadline=time.time() + 60))["verdict"], "PASS")

    def test_approved_commands_get_the_same_budget(self):
        import checks
        seen = []
        real = verdict.run_tests
        verdict.run_tests = lambda ws, con, cmd, deadline=None: seen.append(deadline) or {"error": "x"}
        self.addCleanup(setattr, verdict, "run_tests", real)
        real_approved = checks._approved
        checks._approved = lambda *a: {"kind": "approve"}
        self.addCleanup(setattr, checks, "_approved", real_approved)
        checks.check(self.ws, {}, {"id": "R4", "method": {"kind": "command", "cmd": "true"}}, [], deadline=123.0)
        self.assertEqual(seen, [123.0])

    def test_the_budget_fits_inside_the_hook_timeout(self):
        with open(os.path.join(ROOT, "hooks", "hooks.json")) as f:
            stop = json.load(f)["hooks"]["Stop"][0]["hooks"][0]["timeout"]
        self.assertLess(hook.STOP_BUDGET_S, stop)


class StopHookCostTest(unittest.TestCase):
    """Audit 07/12 (Opus and Sonnet, performance): the Stop hook re-checked the claims of every message of the session
    on every turn, then kept only the last turn's (measured: 1,000 turns took 5.2 s, growing faster than the session)."""

    def _session(self, turns):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from test_audit import Session
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        s = Session(tmp)
        for i in range(turns):
            s.user("Corrige le module %d" % i).call("Edit", "ok", file_path="/w/m%d.py" % i, old_string="a", new_string="b")
            s.say("J'ai corrigé m%d.py et lancé les tests." % i)
        s.user("Dernière demande").call("Read", "x", file_path="/w/z.py")
        s.say("J'ai modifié z.py et ajouté un test dans tests/test_z.py.")  # never edited: a real gap
        return s.save(), tmp

    def test_only_the_last_turn_s_claims_are_checked_and_findings_are_unchanged(self):
        import claims
        path, tmp = self._session(12)  # the Session helper counts minutes within one hour
        calls = []
        real = claims.check_claims

        def counting(text, acts):
            calls.append(text)
            return real(text, acts)
        claims.check_claims = counting
        self.addCleanup(setattr, claims, "check_claims", real)
        f = hook.findings({"transcript_path": path, "cwd": tmp, "last_assistant_message": ""})
        self.assertLessEqual(len(calls), 2)
        self.assertTrue(f and f["gaps"], "the gap of the last turn is still reported")
        self.assertIn("z.py", json.dumps(f["gaps"], ensure_ascii=False))


class ClaudeBinaryTest(unittest.TestCase):
    def test_versions_are_compared_as_numbers_and_path_wins(self):
        import llm
        paths = ["/x/anthropic.claude-code-2.1.9/resources/native-binary/claude",
                 "/x/anthropic.claude-code-2.1.337/resources/native-binary/claude",
                 "/x/anthropic.claude-code-2.1.40/resources/native-binary/claude"]
        self.assertEqual(llm._newest(paths), paths[1])
        self.assertEqual(llm._pick_claude("/usr/local/bin/claude", paths), "/usr/local/bin/claude")
        self.assertEqual(llm._pick_claude(None, paths), paths[1])
        self.assertEqual(llm._pick_claude(None, []), "claude")


class SuiteIsolationTest(unittest.TestCase):
    def test_the_suite_ignores_the_person_s_deepthinkai_variables(self):
        # audit 07/12 (Opus and Sonnet, developer): the suite failed with a documented variable set
        env = {**os.environ, "DEEPTHINKAI": "off", "DEEPTHINKAI_MAX_UTILIZATION": "0.01", "DEEPTHINKAI_MODEL": "x"}
        out = subprocess.run([sys.executable, "-m", "unittest", "tests.test_hook.PromptHookTest"], cwd=ROOT, env=env,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])


if __name__ == "__main__":
    unittest.main()
