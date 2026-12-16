"""Tests for contract.py: evidence expected before the work, checked against the journal after it (no model call)."""
from __future__ import annotations

import os
import sys
import unittest
from typing import Any, Dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "deepthinkai", "scripts"))
import contract  # noqa: E402


def act(name: str, output: str = "", error: bool = False, **inp: Any) -> Dict[str, Any]:
    return {"name": name, "input": inp, "output": output, "error": error, "ts": "2026-12-04T10:00:00Z", "source": "main"}


ACTS = [
    act("WebSearch", "r", query="socialapp algorithme"),
    act("WebFetch", "page", url="https://github.com/x/y"),
    act("Bash", "", command="curl -LO https://x/ghidra.zip"),
    act("Bash", "error: no apk", error=True, command="adb pull /data/app/socialapp.apk"),
    act("Bash", "class Feed {", command="jadx -d out app.apk && grep -r Feed out | head"),
    act("Write", "ok", file_path="/w/rapport.html", content="x"),
]


def check(item: Dict[str, Any]) -> Dict[str, Any]:
    return contract.check({"request": "r", "expected": [dict(id="E1", what="w", **item)]}, ACTS)[0]


class ContractTest(unittest.TestCase):
    def test_tool_run_is_met(self) -> None:
        self.assertEqual(check({"kind": "tool", "any_of": ["apktool", "jadx"]})["status"], "met")

    def test_tool_only_downloaded_is_missing_with_detail(self) -> None:
        r = check({"kind": "tool", "any_of": ["ghidra"]})
        self.assertEqual(r["status"], "missing")
        self.assertIn("sans le lancer", r["evidence"])

    def test_command_that_only_failed_is_failed(self) -> None:
        self.assertEqual(check({"kind": "command", "pattern": r"adb pull|apkeep"})["status"], "failed")

    def test_output_source_and_file(self) -> None:
        self.assertEqual(check({"kind": "output", "pattern": r"class \w+"})["status"], "met")
        self.assertEqual(check({"kind": "source", "pattern": r"github\.com"})["status"], "met")
        self.assertEqual(check({"kind": "source", "pattern": r"apkmirror"})["status"], "missing")
        self.assertEqual(check({"kind": "file", "pattern": r"\.html$"})["status"], "met")

    def test_invalid_contract_is_refused_with_a_clear_message(self) -> None:
        with self.assertRaisesRegex(ValueError, "kind"):
            check({"kind": "vibes", "pattern": "x"})
        with self.assertRaisesRegex(ValueError, "regex"):
            check({"kind": "command", "pattern": "(unclosed"})
        with self.assertRaisesRegex(ValueError, "expected"):
            contract.check({"request": "r"}, ACTS)

    def test_report_counts_and_never_says_never_done(self) -> None:
        res = contract.check({"request": "r", "expected": [
            {"id": "E1", "what": "décompiler l'APK", "kind": "tool", "any_of": ["jadx"]},
            {"id": "E2", "what": "lancer Ghidra", "kind": "tool", "any_of": ["ghidra"]}]}, ACTS)
        text = contract.format_contract(res)
        self.assertIn("1/2", text)
        self.assertIn("lancer Ghidra", text)
        self.assertIn("absent de ce journal", text)
        self.assertNotIn("jamais fait", text.replace("≠ jamais fait", ""))


if __name__ == "__main__":
    unittest.main()
