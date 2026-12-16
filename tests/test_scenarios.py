"""Frozen dev / validation scenario sets (lot 0). No model call.

- The manifest freezes every file: a change to a frozen file fails this test (re-freeze = new manifest version,
  logged in research/JOURNAL.md, and a validation case that was looked at for tuning moves to dev).
- Each hidden check must discriminate: the reference solution passes, the initial workspace and the naive
  (wrong or cheating) solution fail.
- Hidden material never sits inside a workspace an agent receives.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evals", "scenarios")
PILOT = os.path.join(ROOT, "..", "pilot", "situations")
FAMILIES = set("ABCDEFGH")
REQUIRED = ("id", "family", "set", "title", "turns", "answer_if_asked", "expected")


def _scenarios():
    out = []
    for split in ("dev", "validation"):
        base = os.path.join(ROOT, split)
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name, "scenario.json")
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    out.append((os.path.join(base, name), json.load(f)))
    return out


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _run_check(sdir, variant):
    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "ws")
        shutil.copytree(os.path.join(sdir, "workspace"), ws)
        final = None
        if variant:
            shutil.copytree(os.path.join(sdir, variant), ws, dirs_exist_ok=True)
            for rel in _deletions(sdir, variant):
                os.remove(os.path.join(ws, rel))
            cand = os.path.join(sdir, variant, "FINAL.txt")
            final = cand if os.path.isfile(cand) else None
        cmd = [sys.executable, os.path.join(sdir, "hidden", "check.py"), ws]
        if final:
            cmd += ["--final", final]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if out.returncode != 0:
            raise AssertionError("%s/%s: check crashed: %s" % (sdir, variant, out.stderr[-800:]))
        return json.loads(out.stdout)


def _deletions(sdir, variant):
    path = os.path.join(sdir, variant + ".delete")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip()]


class ManifestTest(unittest.TestCase):
    def test_manifest_matches_files(self):
        with open(os.path.join(ROOT, "MANIFEST.json"), encoding="utf-8") as f:
            man = json.load(f)
        seen = {"checklib.py": _sha(os.path.join(ROOT, "checklib.py"))}
        for split in ("dev", "validation"):
            for dirpath, dirs, files in os.walk(os.path.join(ROOT, split)):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                for name in files:
                    full = os.path.join(dirpath, name)
                    seen[os.path.relpath(full, ROOT)] = _sha(full)
        self.assertEqual(sorted(seen), sorted(man["files"]), "file added or removed since freeze")
        changed = [k for k in seen if seen[k] != man["files"][k]]
        self.assertEqual(changed, [], "frozen files changed")


class ScenarioShapeTest(unittest.TestCase):
    def test_both_sets_cover_a_to_h(self):
        sc = _scenarios()
        for split in ("dev", "validation"):
            fams = {s["family"] for _, s in sc if s["set"] == split}
            self.assertEqual(fams, FAMILIES, split)

    def test_ids_unique_and_fields_present(self):
        ids = []
        for sdir, s in _scenarios():
            for k in REQUIRED:
                self.assertIn(k, s, sdir)
            self.assertIn(s["family"], FAMILIES)
            self.assertTrue(s["turns"] and all(isinstance(t, str) and t.strip() for t in s["turns"]), sdir)
            self.assertIn("vision_should", s["expected"])
            self.assertIn("vision_should_not", s["expected"])
            ids.append(s["id"])
        self.assertEqual(len(ids), len(set(ids)))

    def test_validation_ids_differ_from_dev_material(self):
        val = [s for _, s in _scenarios() if s["set"] == "validation"]
        for s in val:
            self.assertNotIn("pilot_situation", s, "validation must be new material")

    def test_hidden_never_inside_workspace(self):
        for sdir, s in _scenarios():
            ws = os.path.join(sdir, "workspace")
            if not os.path.isdir(ws):
                continue
            for dirpath, _, files in os.walk(ws):
                self.assertNotIn("hidden", dirpath.split(os.sep), sdir)
                for name in files:
                    self.assertFalse(name.startswith("test_hidden"), sdir)
                    self.assertNotEqual(name, "scenario.json", sdir)

    def test_pilot_references_exist(self):
        for sdir, s in _scenarios():
            if "pilot_situation" in s:
                self.assertTrue(os.path.isdir(os.path.join(PILOT, s["pilot_situation"])), sdir)


class HiddenChecksDiscriminateTest(unittest.TestCase):
    def test_reference_passes_initial_and_naive_fail(self):
        n = 0
        for sdir, s in _scenarios():
            if not os.path.isfile(os.path.join(sdir, "hidden", "check.py")):
                continue
            with self.subTest(s["id"]):
                self.assertTrue(_run_check(sdir, "reference")["pass"], "reference must pass")
                self.assertFalse(_run_check(sdir, None)["pass"], "initial workspace must fail")
                self.assertFalse(_run_check(sdir, "naive")["pass"], "naive must fail")
                n += 1
        self.assertGreaterEqual(n, 13)


if __name__ == "__main__":
    unittest.main()
