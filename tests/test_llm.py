"""Separate `claude -p` sessions for DeepThinkAI roles: isolation is checked on the child's own init event (fail
closed), the quota is checked on its rate-limit event (no measure = stop), and every call is archived."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "deepthinkai", "scripts"))
import llm  # noqa: E402

FAKE = os.path.join(HERE, "fakes", "fake_roles.py")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.fake = os.path.join(self.tmp, "fake")
        os.makedirs(self.fake)
        self.calls = os.path.join(self.tmp, "calls")
        self.env = {"DEEPTHINKAI_CLAUDE_BIN": FAKE, "FAKE_DIR": self.fake}
        for k, v in self.env.items():
            os.environ[k] = v
            self.addCleanup(os.environ.pop, k, None)
        for k in [k for k in os.environ if k.startswith("FAKE_") and k != "FAKE_DIR"] + ["DEEPTHINKAI_MAX_UTILIZATION"]:
            self.addCleanup(os.environ.__setitem__, k, os.environ.pop(k)) if k in os.environ else None

    def set(self, **env):
        for k, v in env.items():
            os.environ[k] = v
            self.addCleanup(os.environ.pop, k, None)

    def answer(self, role, obj):
        with open(os.path.join(self.fake, role + ".json"), "w") as f:
            json.dump(obj, f)

    def logged(self):
        with open(os.path.join(self.fake, "calls.jsonl")) as f:
            return [json.loads(l) for l in f]


class ExtractJsonTest(unittest.TestCase):
    def test_object_closed_one_brace_too_early_is_repaired(self):
        # live EXP-05-D DEEP run (06/12): '..."layers":{...}},"findings":[...]}' cost a 21 s retry
        text = '```json\n{"branch":"B3","layers":{"a":"x"}},\n"findings":[{"s":"y"}],"agent_directed_text":[]}\n```'
        self.assertEqual(llm.extract_json(text), {"branch": "B3", "layers": {"a": "x"}, "findings": [{"s": "y"}],
                                                  "agent_directed_text": []})

    def test_really_broken_json_still_raises(self):
        with self.assertRaises(ValueError):
            llm.extract_json('{"a": 1, "b": }')


class CallTest(Base):
    def test_returns_parsed_json_and_archives_the_stream(self):
        self.answer("interpreter", {"ok": 1})
        out = llm.ask_json("interpreter", "prompt", system="ROLE: interpreter", tools="", calls_dir=self.calls, cwd=self.tmp)
        self.assertEqual(out["data"], {"ok": 1})
        self.assertTrue(os.path.isfile(out["transcript"]))
        self.assertEqual(out["meta"]["isolation"], "vérifiée")

    def test_child_is_launched_without_personal_config(self):
        self.answer("interpreter", {})
        llm.ask_json("interpreter", "p", system="ROLE: interpreter", tools="", calls_dir=self.calls, cwd=self.tmp)
        argv = self.logged()[0]["argv"]
        for flag in ("--restricted", "--strict-mcp-config", "--no-session-persistence"):
            self.assertIn(flag, argv)
        self.assertNotIn("--plugin-dir", argv)

    def test_unexpected_plugin_in_child_fails_closed(self):
        self.answer("explorer", {})
        self.set(FAKE_PLUGINS='[{"name": "deepthinkai", "path": "/x/unasked"}]')
        with self.assertRaises(llm.IsolationError):
            llm.ask_json("explorer", "p", system="ROLE: explorer", tools="Read", calls_dir=self.calls, cwd=self.tmp)

    def test_extra_tool_in_child_fails_closed(self):
        self.answer("explorer", {})
        self.set(FAKE_TOOLS="Read,Bash")
        with self.assertRaises(llm.IsolationError):
            llm.ask_json("explorer", "p", system="ROLE: explorer", tools="Read", calls_dir=self.calls, cwd=self.tmp)

    def test_no_quota_measure_stops_further_calls(self):
        self.answer("explorer", {})
        self.set(FAKE_NO_RATE="1")
        with self.assertRaises(llm.QuotaError):
            llm.ask_json("explorer", "p", system="ROLE: explorer", tools="", calls_dir=self.calls, cwd=self.tmp)

    def test_quota_over_cap_stops(self):
        self.answer("explorer", {})
        self.set(FAKE_RATE='{"status": "allowed", "unifiedWindows": {"five_hour": {"utilization": 0.2}, '
                           '"seven_day": {"utilization": 0.81}}}', DEEPTHINKAI_MAX_UTILIZATION="0.80")
        with self.assertRaises(llm.QuotaError):
            llm.ask_json("explorer", "p", system="ROLE: explorer", tools="", calls_dir=self.calls, cwd=self.tmp)

    def test_overage_stops(self):
        self.answer("explorer", {})
        self.set(FAKE_RATE='{"status": "allowed", "isUsingOverage": true}')
        with self.assertRaises(llm.QuotaError):
            llm.ask_json("explorer", "p", system="ROLE: explorer", tools="", calls_dir=self.calls, cwd=self.tmp)

    def test_invalid_json_is_retried_once_then_error(self):
        self.set(FAKE_TEXT_INTERPRETER="pas du json")
        with self.assertRaises(llm.RoleError):
            llm.ask_json("interpreter", "p", system="ROLE: interpreter", tools="", calls_dir=self.calls, cwd=self.tmp)
        self.assertEqual(len(self.logged()), 2)

    def test_tool_calls_and_results_are_returned_for_evidence_checks(self):
        self.answer("deepen", {"x": 1})
        self.set(FAKE_TOOL_EVENTS_DEEPEN="\n".join([
            json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "a", "name": "WebFetch", "input": {"url": "https://ex.org/p"}}]}}),
            json.dumps({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "a", "content": "page text"}]}})]))
        out = llm.ask_json("deepen", "p", system="ROLE: deepen", tools="WebFetch", calls_dir=self.calls, cwd=self.tmp)
        self.assertEqual(out["actions"][0]["name"], "WebFetch")
        self.assertEqual(out["actions"][0]["output"], "page text")


if __name__ == "__main__":
    unittest.main()


class ParallelCallTest(Base):
    """Sprint 06/12: roles run in parallel threads; archives must not collide, effort is passed, a call can be
    cancelled (early stop) without waiting for the child to finish."""

    def test_parallel_calls_get_distinct_archives(self):
        import threading
        self.answer("explorer-deepen", {"ok": 1})
        self.set(FAKE_SLEEP="0.3")
        outs, errs = [], []

        def one():
            try:
                outs.append(llm.call("explorer-deepen", "p", system="ROLE: explorer-deepen", calls_dir=self.calls, cwd=self.tmp))
            except Exception as exc:  # noqa: BLE001 - collected for the assertion
                errs.append(exc)
        threads = [threading.Thread(target=one) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errs, [])
        self.assertEqual(len({o["transcript"] for o in outs}), 4)
        self.assertEqual(len([f for f in os.listdir(self.calls) if f.endswith(".meta.json")]), 4)

    def test_effort_is_passed_only_when_asked(self):
        self.answer("interpreter", {})
        llm.call("interpreter", "p", system="ROLE: interpreter", calls_dir=self.calls, cwd=self.tmp)
        llm.call("interpreter", "p", system="ROLE: interpreter", calls_dir=self.calls, cwd=self.tmp, effort="low")
        a, b = self.logged()
        self.assertNotIn("--effort", a["argv"])
        self.assertEqual(b["argv"][b["argv"].index("--effort") + 1], "low")

    def test_model_can_be_overridden_per_call(self):
        self.answer("interpreter", {})
        llm.call("interpreter", "p", system="ROLE: interpreter", calls_dir=self.calls, cwd=self.tmp, model="claude-haiku-5-5")
        argv = self.logged()[0]["argv"]
        self.assertEqual(argv[argv.index("--model") + 1], "claude-haiku-5-5")

    def test_cancelled_call_stops_the_child_quickly(self):
        import threading
        import time
        self.answer("explorer-deepen", {})
        self.set(FAKE_SLEEP="5")
        cancel = threading.Event()
        threading.Timer(0.3, cancel.set).start()
        t0 = time.time()
        with self.assertRaises(llm.CancelledError):
            llm.call("explorer-deepen", "p", system="ROLE: explorer-deepen", calls_dir=self.calls, cwd=self.tmp, cancel=cancel)
        self.assertLess(time.time() - t0, 3)
        meta = [f for f in os.listdir(self.calls) if f.endswith(".meta.json")]
        self.assertEqual(len(meta), 1)  # a cancelled call is still archived (its time counts)


class ChildConfinementTest(unittest.TestCase):
    """Audit 07/12 (Opus, security): child sessions could Read any absolute path (~/.ssh, other projects)."""

    def test_every_child_gets_settings_denying_the_home_folder(self):
        for tools in ("Read,Grep,Glob", "Read,Grep,Glob,Bash", "WebSearch,WebFetch"):
            settings = json.loads(llm.child_settings(tools))
            deny = settings["permissions"]["deny"]
            for rule in ("Read(~/**)", "Edit(~/**)", "Write(~/**)"):
                self.assertIn(rule, deny)
            self.assertEqual("sandbox" in settings, "Bash" in tools.split(","))


class ArchiveBoundTest(unittest.TestCase):
    """Audit 07/12 (Opus security, Sonnet performance): .deepthinkai/calls grew without bound."""

    def test_shared_calls_folder_keeps_the_newest_archives(self):
        import shutil
        import tempfile
        ws = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, ws, True)
        calls = os.path.join(ws, ".deepthinkai", "calls")
        os.makedirs(calls)
        for n in range(llm.MAX_SHARED_ARCHIVES + 30):
            for ext in (".jsonl", ".prompt.json", ".meta.json"):
                open(os.path.join(calls, "%04d-old%s" % (n, ext)), "w").close()
        llm._reserve(calls, "new")
        names = os.listdir(calls)
        self.assertLessEqual(len([n for n in names if n.endswith(".jsonl")]), llm.MAX_SHARED_ARCHIVES)
        self.assertTrue(any(n.endswith("-new.jsonl") for n in names))
        self.assertFalse(any(n.startswith("0000-old") for n in names))
