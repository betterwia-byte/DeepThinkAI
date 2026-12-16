"""Specialised probes of 09/12 (tests that cannot fail, docs versus repository, structure/logic/time of data).
Each "legit_*" case is a false alarm found on 29 third-party repositories (research/repos) and fixed; each "finds_*"
case is what the probe exists for. Measured: test probe 161 flagged files -> 0 on 47 101 tests; docs probe 727 -> 13;
data probe 108 -> 5 (40 folders)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "deepthinkai", "scripts"))
import hook  # noqa: E402
import probe_data  # noqa: E402
import probe_docs  # noqa: E402
import probe_tests  # noqa: E402
import probes  # noqa: E402


def _tree(files: dict) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    for rel, body in files.items():
        p = os.path.join(tmp.name, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(body if isinstance(body, str) else json.dumps(body))
    return tmp


class TestProbeTest(unittest.TestCase):
    SRC = '''
import unittest, pytest
from conftest import run_case
def _check(x): assert x
def test_ok(): assert 1 + 1 == 2
def test_empty(): x = compute()
def test_const(): assert True
def test_same(): a = f(); assert a == a
def test_two_builds(): assert make().fp == make().fp
def test_helper(): _check(f())
def test_conftest_helper(): run_case("c1")
def test_raises():
    with pytest.raises(ValueError): f()
def test_none_is_a_noop(): f(None)
def test_conditional_skip():
    if not HAS_SH:
        pytest.skip("sh unavailable")
    assert run() == 0
def test_swallow():
    try:
        assert f() == 3
    except Exception:
        pass
class T(unittest.TestCase):
    def test_eq(self): self.assertEqual(f(), 2)
    def test_true(self): self.assertTrue(True)
    @unittest.skip("later")
    def test_skip(self): pass
'''

    def test_finds_tests_that_cannot_fail_and_spares_legit_ones(self) -> None:
        r = probe_tests.scan_python("/x/test_a.py", self.SRC)
        self.assertEqual(r["no_assert"], ["test_empty"])
        self.assertEqual(sorted(c.split(" ")[0] for c in r["constant"]), ["test_const", "test_same", "test_true"])
        self.assertEqual(r["swallowed"], ["test_swallow"])
        self.assertEqual(r["skipped"], 1)

    def test_one_test_without_assertion_in_a_real_suite_is_not_reported(self) -> None:
        with _tree({"tests/test_a.py": "def test_a(): assert f()\ndef test_b(): g()\ndef test_c(): assert h()\n"}) as t:
            self.assertEqual(probe_tests.scan(t), [])

    def test_a_whole_file_without_assertions_is_reported(self) -> None:
        with _tree({"tests/test_a.py": "def test_a(): f()\ndef test_b(): g()\ndef test_c(): h()\n"}) as t:
            self.assertEqual(len(probe_tests.scan(t)), 1)

    def test_a_test_claude_just_wrote_is_checked_strictly(self) -> None:
        with _tree({"test_new.py": "def test_a(): assert f()\ndef test_b(): g()\n"}) as t:
            text = probes.check_written_test(os.path.join(t, "test_new.py"))
            self.assertIn("test_b", text)
            self.assertEqual(probes.check_written_test(os.path.join(t, "nothing.py")), "")

    def test_js_code_quoted_in_strings_is_not_read_as_tests(self) -> None:
        src = "it('counts', () => {\n const code = `test('x', () => { expect(1).toBe(1) })`\n expect(count(code)).toBe(1)\n})\n"
        self.assertEqual(probe_tests.scan_js("a.test.js", src)["no_assert"], [])


class DocsProbeTest(unittest.TestCase):
    def test_finds_missing_script_target_file_and_env(self) -> None:
        files = {"package.json": {"scripts": {"dev": "vite"}}, "Makefile": "build:\n\tcc x.c\n",
                 "README.md": "See [guide](docs/guide.md).\n```bash\nnpm run dev\nnpm run deploy\nmake build\nmake release\n"
                              "python scripts/seed.py\n```\n",
                 ".env.example": "API_KEY=\n", "app.py": "import os\nos.environ.get('API_KEY')\nos.getenv('DB_URL')\n"}
        with _tree(files) as t:
            what = {(f["kind"], f["what"]) for f in probe_docs.scan(t)}
        self.assertIn(("missing_path", "docs/guide.md"), what)
        self.assertIn(("missing_script", "npm run deploy"), what)
        self.assertIn(("missing_target", "make release"), what)
        self.assertTrue(any(k == "missing_file" for k, _ in what))
        self.assertTrue(any(k == "undocumented_env" and "DB_URL" in w for k, w in what))
        self.assertFalse(any("dev" in w or "make build" in w for _, w in what))

    def test_legit_prose_other_folders_file_runs_and_history(self) -> None:
        files = {"package.json": {"scripts": {}}, "backend/Makefile": "test:\n\tpytest\n", "src/cli.ts": "",
                 "README.md": "```bash\nmake all tests pass\ncd backend && make test\nbun run src/cli.ts validate\n```\n"
                              "`make migrate` does not exist on purpose.\n",
                 "README_fr.md": "```bash\nmake test\n```\n",
                 "CHANGELOG.md": "Removed [old](scripts/old.py).\n", "docs/a.md": "[gen](../_generated/list.md)\n"}
        with _tree(files) as t:
            self.assertEqual(probe_docs.scan(t), [])


class DataProbeTest(unittest.TestCase):
    def _recs(self, n: int = 40) -> list:
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        return [{"id": "r%03d" % i, "price": i * 1.5, "created_at": (base + timedelta(days=i)).isoformat(),
                 "updated_at": (base + timedelta(days=i + 1)).isoformat(), "tag": "t%d" % (i % 5)} for i in range(n)]

    def test_a_clean_collection_says_nothing(self) -> None:
        with _tree({"data/items.json": self._recs()}) as t:
            self.assertEqual(probe_data.scan(t), [])

    def test_finds_each_planted_kind(self) -> None:
        recs = self._recs()
        del recs[7]["tag"]
        recs[9]["price"] = "N/A"
        recs[11]["id"] = recs[12]["id"]
        recs[13]["updated_at"] = "2024-01-01T00:00:00+00:00"
        recs[15]["created_at"] = (datetime.now(timezone.utc) + timedelta(days=400)).isoformat()
        train = [{"q": "question %d" % i, "a": i, "src": "s"} for i in range(30)]
        test = [{"q": "question %d" % i, "a": i, "src": "s"} for i in range(25, 45)]
        with _tree({"data/items.json": recs, "data/train.jsonl": "\n".join(json.dumps(r) for r in train),
                    "data/test.jsonl": "\n".join(json.dumps(r) for r in test)}) as t:
            kinds = {f["kind"] for f in probe_data.scan(t)}
        self.assertEqual(kinds, {"missing_field", "mixed_type", "duplicate_id", "inverted_pair", "future_date", "leakage"})

    def test_legit_repeated_runs_nested_items_and_deadlines(self) -> None:
        runs = [{"id": "case%d" % (i % 10), "run": i // 10, "score": i % 3} for i in range(60)]  # 10 cases x 6 runs
        nested = {"cases": [{"id": "P%d" % i, "turns": [{"id": "c1"}, {"id": "c2"}]} for i in range(25)]}
        future = [{"task": "t%d" % i, "deadline": "2099-01-0%dT00:00:00" % (1 + i % 9)} for i in range(25)]
        with _tree({"runs.json": runs, "cases.json": nested, "tasks.json": future}) as t:
            self.assertEqual(probe_data.scan(t), [])


class GeneralisationTest(unittest.TestCase):
    """Misses of the blind Codex set 2: names no list anticipates."""

    def test_ids_twins_learned_order_and_literal_asserts(self) -> None:
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        recs = [{"work_ref": "MUR-%04d" % i, "immersed_at": (base + timedelta(days=i)).isoformat(),
                 "lifted_at": (base + timedelta(days=i, hours=5)).isoformat(), "n": i} for i in range(40)]
        recs[12]["work_ref"] = recs[30]["work_ref"]
        recs[7]["lifted_at"] = (base + timedelta(days=6)).isoformat()
        fit = [{"tile_key": "ROO-%04d" % i, "material": "clay", "score": i} for i in range(30)]
        held = [{"tile_key": "ROO-%04d" % i, "material": "clay", "score": i} for i in range(28, 50)]
        with _tree({"data/murals.jsonl": "\n".join(json.dumps(r) for r in recs),
                    "corpus/roof.jsonl": "\n".join(json.dumps(r) for r in fit),
                    "corpus/validation.jsonl": "\n".join(json.dumps(r) for r in held)}) as t:
            kinds = {f["kind"] for f in probe_data.scan(t)}
        self.assertTrue({"duplicate_id", "inverted_pair", "leakage"} <= kinds, kinds)
        src = "def test_f(self):\n    expected = 'a: 2'\n    fmt({'a': 2})\n    self.assertEqual(expected, 'a: 2')\n"
        self.assertEqual(len(probe_tests.scan_python("/x/test_f.py", src)["constant"]), 1)

    def test_a_documented_skew_is_said_as_documented(self) -> None:
        import datascan
        rows = "check,position\n" + "\n".join("v%d,%s" % (i, "closed" if i % 40 else "open") for i in range(120))
        with _tree({"data/vents.csv": rows, "README.md": "The fixture contains 117 closed entries out of 120 by design."}) as t:
            self.assertIn("annoncé dans README.md", datascan.format_findings(datascan.scan(t)))

    def test_parts_never_opened_are_listed(self) -> None:
        import coverage
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from test_audit import Session
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "src", "tool")
            for rel in ("README.md", "src/a.py", "src/b.py", "data/x.json", "data/y.json", "tests/test_a.py", "tests/test_b.py"):
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                open(os.path.join(repo, rel), "w").close()
            s = Session(tmp).user("Analyse ce dépôt.")
            s.call("Bash", "Cloning…", command="cd %s/src && git clone https://github.com/x/tool" % tmp)
            s.call("Bash", "", command="cat %s/README.md %s/src/a.py %s/src/b.py" % (repo, repo, repo))
            from audit import load_session
            text = coverage.format_unexplored(coverage.unexplored(load_session(s.save())["actions"]))
        self.assertIn("data/ (2 fichiers)", text)
        self.assertIn("tests/ (2 fichiers)", text)
        self.assertNotIn("src/", text)


class HookWiringTest(unittest.TestCase):
    def test_a_clone_brings_the_facts_of_every_probe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "quiz")
            quiz = [{"id": "q%d" % i, "correct": 1 if i % 30 else 2, "level": i % 4} for i in range(100)]
            files = {"data/quiz.json": json.dumps(quiz), "tests/test_quiz.py": "def test_a(): load()\ndef test_b(): load()\ndef test_c(): load()\n"}
            for rel, body in files.items():
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                with open(os.path.join(repo, rel), "w") as f:
                    f.write(body)
            out = hook.on_post_tool({"tool_name": "Bash", "cwd": tmp,
                                     "tool_input": {"command": "git clone https://github.com/x/quiz"}})
            text = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("[données]", text)
            self.assertIn("correct", text)
            self.assertIn("[tests]", text)

    def test_writing_a_test_that_cannot_fail_is_said_at_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "test_x.py")
            with open(path, "w") as f:
                f.write("def test_x():\n    assert True\n")
            out = hook.on_post_tool({"tool_name": "Write", "cwd": tmp, "tool_input": {"file_path": path}})
            self.assertIn("assert True", out["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
