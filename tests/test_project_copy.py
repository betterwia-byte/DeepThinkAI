"""Sprint 06/12: every Explorer/Challenger session works on a copy of the project. On a real 1.3 GB repository
(mostly git-ignored clones) one copy took 27-30 s and 58,700 files. In a git repository only what git sees as the
project is copied (tracked + untracked not ignored); instruction files and .git never; outside git, heavy dirs skipped."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "deepthinkai", "scripts"))
import workspace  # noqa: E402


def write(root, rel, text="x"):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def listing(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs)


class ProjectCopyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.ws = os.path.join(self.tmp, "ws")
        for rel in ("app/main.py", "data/rules.md", "CLAUDE.md", "research/repos/big/x.py", "node_modules/m/i.js",
                    "app/__pycache__/main.pyc"):
            write(self.ws, rel)

    def copy(self):
        c = workspace._project_copy(self.ws)
        self.addCleanup(shutil.rmtree, os.path.dirname(c), True)
        return c

    def test_git_repository_copies_only_what_git_sees_as_the_project(self):
        write(self.ws, ".gitignore", "research/repos/\n")
        subprocess.run(["git", "init", "-q", self.ws], check=True)
        subprocess.run(["git", "-C", self.ws, "add", "app/main.py", ".gitignore"], check=True)
        write(self.ws, "notes/new.txt")  # untracked, not ignored: part of the project
        # heavy dependency folders are skipped even when the .gitignore forgets them
        self.assertEqual(listing(self.copy()), [".gitignore", "app/main.py", "data/rules.md", "notes/new.txt"])

    def test_outside_git_heavy_and_instruction_dirs_are_skipped(self):
        got = listing(self.copy())
        self.assertIn("app/main.py", got)
        self.assertIn("research/repos/big/x.py", got)
        for absent in ("CLAUDE.md", "node_modules/m/i.js", "app/__pycache__/main.pyc"):
            self.assertNotIn(absent, got)

    def test_a_link_is_copied_as_content_so_writes_never_reach_the_target(self):
        outside = os.path.join(self.tmp, "outside.txt")
        write(self.tmp, "outside.txt", "original")
        os.symlink(outside, os.path.join(self.ws, "app", "lien.txt"))
        os.symlink(os.path.join(self.tmp, "absent"), os.path.join(self.ws, "app", "casse.txt"))
        for git in (False, True):
            if git:
                subprocess.run(["git", "init", "-q", self.ws], check=True)
            c = self.copy()
            self.assertFalse(os.path.islink(os.path.join(c, "app", "lien.txt")))
            write(c, "app/lien.txt", "modifié")
            with open(outside) as f:
                self.assertEqual(f.read(), "original")

    def test_copy_is_never_the_original(self):
        c = self.copy()
        write(c, "app/main.py", "changed")
        with open(os.path.join(self.ws, "app", "main.py")) as f:
            self.assertEqual(f.read(), "x")


if __name__ == "__main__":
    unittest.main()


class SecretFilesTest(unittest.TestCase):
    """Audit 07/12 (Sonnet, security): .env, private keys and credential files went into every child session's copy,
    and from there into its archived exchanges."""

    def test_secret_files_stay_out_of_the_copy_and_their_names_are_listed(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        for rel in (".env", ".env.local", "id_rsa", "deploy/server.key", "cert.pem", "config/secrets.json",
                    ".npmrc", "app.py", ".env.example", "secrets_manager.py", "docs/keys.md"):
            write(tmp, rel, "API_KEY=sk-live-123" if "env" in rel else "x")
        copy = workspace._project_copy(tmp)
        self.addCleanup(shutil.rmtree, os.path.dirname(copy), True)
        got = listing(copy)
        for rel in (".env", ".env.local", "id_rsa", "deploy/server.key", "cert.pem", "config/secrets.json", ".npmrc"):
            self.assertNotIn(rel, got)
        for rel in ("app.py", ".env.example", "secrets_manager.py", "docs/keys.md"):
            self.assertIn(rel, got)
        with open(os.path.join(copy, workspace.OMITTED_NOTE), encoding="utf-8") as f:
            note = f.read()
        self.assertIn(".env", note)
        self.assertNotIn("sk-live", note)
