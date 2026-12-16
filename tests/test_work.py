"""Tests for work.py: the profile of the work a session journal really shows (sources, commands, files)."""
from __future__ import annotations

import os
import sys
import unittest
from typing import Any, Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "deepthinkai", "scripts"))
import work  # noqa: E402


def act(name: str, output: str = "", error: bool = False, **inp: Any) -> Dict[str, Any]:
    return {"name": name, "input": inp, "output": output, "error": error, "ts": "2026-12-04T10:00:00Z", "source": "main"}


class ProfileTest(unittest.TestCase):
    def setUp(self) -> None:
        self.acts: List[Dict[str, Any]] = [
            act("WebSearch", query="socialapp algorithme"),
            act("WebSearch", query="socialapp reverse engineering"),
            act("WebFetch", url="https://fr.wikipedia.org/wiki/Application_mobile"),
            act("WebFetch", url="https://blocked.example.com/x", error=True),
            act("Bash", command="curl -sL https://raw.githubusercontent.com/a/b/main/README.md -o r.md"),
            act("Bash", command="jadx -d out app.apk", error=True),
            act("Read", file_path="/w/out/Main.java"),
            act("Write", file_path="/w/rapport.html", content="<h1>x</h1>"),
            act("Edit", file_path="/w/rapport.html", old_string="x", new_string="y"),
            act("mcp__rea__decompile_all", path="app.apk"),
            act("mcp__rea__list_strings"),
            act("mcp__claude-artifacts__publish_files"),
            act("Agent", prompt="explore"),
        ]

    def test_counts_sources_searched_versus_pages_really_read(self) -> None:
        p = work.profile(self.acts)
        self.assertEqual(p["web_searches"], ["socialapp algorithme", "socialapp reverse engineering"])
        self.assertEqual(p["domains_read"], ["fr.wikipedia.org", "raw.githubusercontent.com"])
        self.assertEqual(p["fetch_failed"], 1)

    def test_counts_commands_files_and_technical_tools(self) -> None:
        p = work.profile(self.acts)
        self.assertEqual((p["commands"], p["commands_failed"]), (2, 1))
        self.assertEqual(p["files_read"], ["Main.java"])
        self.assertEqual(p["files_written"], ["rapport.html"])
        self.assertEqual(p["technical_tools"], {"rea": 2})
        self.assertEqual(p["subagents"], 1)

    def test_errors_printed_by_commands_that_exit_zero_are_counted(self) -> None:
        # Live test 04/12: a SyntaxError in the output of a command that ended with `; ls` (exit 0).
        p = work.profile([act("Bash", '  File "gen.py", line 4\nSyntaxError: invalid syntax\nindex.html', command="python3 gen.py; ls"),
                          act("Bash", "ok", command="ls")])
        self.assertEqual((p["commands"], p["commands_failed"], p["commands_error_output"]), (2, 0, 1))
        self.assertIn("1 avec une erreur dans sa sortie", work.format_profile(p))

    def test_local_addresses_are_grouped(self) -> None:
        p = work.profile([act("WebFetch", url="http://127.0.0.1:9333/json"), act("WebFetch", url="http://localhost:3000/")])
        self.assertEqual(p["domains_read"], ["local"])

    def test_line_says_what_was_done_and_what_was_not(self) -> None:
        line = work.format_profile(work.profile([act("WebSearch", query="q"), act("Write", file_path="/w/a.html")]))
        self.assertIn("1 recherche web", line)
        self.assertIn("aucune source récupérée", line)
        self.assertIn("aucune commande", line)
        self.assertIn("aucun outil technique", line)
        self.assertIn("a.html", line)

    def test_line_names_domains_and_failures(self) -> None:
        line = work.format_profile(work.profile(self.acts))
        self.assertIn("fr.wikipedia.org", line)
        self.assertIn("2 commandes (1 en erreur)", line)
        self.assertIn("rea ×2", line)


if __name__ == "__main__":
    unittest.main()
