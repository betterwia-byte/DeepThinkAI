"""User messages only (AC3): the request-derived contract and the Explorer brief are built from what the user typed,
never from Claude's answers, tool output, system reminders, hook context, task notifications or compaction summaries."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "deepthinkai", "scripts"))
import session  # noqa: E402


def ev(kind, content, **flags):
    return json.dumps({"type": kind, "message": {"role": kind, "content": content}, **flags})


class UserMessagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.path = os.path.join(self.tmp, "s.jsonl")

    def write(self, *lines):
        with open(self.path, "w") as f:
            f.write("\n".join(lines) + "\n")

    def test_keeps_typed_messages_in_order(self):
        self.write(ev("user", "Corrige le calcul de TVA."),
                   ev("assistant", [{"type": "text", "text": "Je regarde."}]),
                   ev("user", [{"type": "text", "text": "Sans toucher aux tests."}]))
        self.assertEqual(session.user_messages(self.path), ["Corrige le calcul de TVA.", "Sans toucher aux tests."])

    def test_drops_tool_results_meta_compaction_notifications_and_interruptions(self):
        self.write(ev("user", "Vrai message."),
                   ev("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "sortie d'outil"}]),
                   ev("user", "[Image: original 10x10]", isMeta=True),
                   ev("user", "This session is being continued from a previous conversation", isCompactSummary=True),
                   ev("user", "<task-notification> <task-id>x</task-id></task-notification>"),
                   ev("user", "<command-name>/deepthinkai:contrat</command-name>"),
                   ev("user", "<local-command-stdout>ok</local-command-stdout>"),
                   ev("user", "[Request interrupted by user]"),
                   ev("attachment", "contexte de hook"))
        self.assertEqual(session.user_messages(self.path), ["Vrai message."])

    def test_strips_system_reminders_inside_a_user_message(self):
        self.write(ev("user", [{"type": "text", "text": "<system-reminder>règles</system-reminder>"},
                               {"type": "text", "text": "Ma demande <system-reminder>x</system-reminder>ici."}]))
        self.assertEqual(session.user_messages(self.path), ["Ma demande ici."])

    def test_unreadable_lines_are_skipped_not_fatal(self):
        self.write("not json", ev("user", "ok"))
        self.assertEqual(session.user_messages(self.path), ["ok"])


class QuoteTest(unittest.TestCase):
    MSGS = ["Il faut que le prix s'affiche « 1 234,50 € » pour les clients.", "Ne change PAS l'export CSV."]

    def test_verbatim_quote_found_modulo_case_spaces_and_quote_marks(self):
        self.assertTrue(session.quoted("ne change pas  l'export csv", self.MSGS))
        self.assertTrue(session.quoted('"1 234,50 €"', self.MSGS))
        self.assertTrue(session.quoted("Ne change PAS l’export CSV", self.MSGS))

    def test_paraphrase_or_invention_is_not_a_quote(self):
        self.assertFalse(session.quoted("garder l'export CSV identique", self.MSGS))
        self.assertFalse(session.quoted("", self.MSGS))
        self.assertFalse(session.quoted("le", self.MSGS))  # too short to anchor anything


if __name__ == "__main__":
    unittest.main()
