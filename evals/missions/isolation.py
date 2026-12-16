"""Isolation of third-party code (SlopCodeBench tests, reference solutions, programs written by the agents) during
grading. macOS sandbox-exec, stricter than the Auditor's: no network at all, NO READ under /Users (the person's data,
the benchmark checkout, the results), none in the rest of the temporary folder, writes only in the grading folder.

pytest lives in the person's user site (under /Users): the needed packages are copied once into the grading folder,
and put on the path of the pytest process only. The program under test runs with the system python3 and no user
site, exactly like the agent did (its sandbox could not read /Users either).

preflight() proves the isolation by trying, from inside the sandbox, what must be refused (and what must work);
grading refuses to run when any check fails (fail closed).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

SANDBOX_EXEC = "/usr/bin/sandbox-exec"
# The bench's own Python 3.12 (SlopCodeBench's version; its reference solutions and tests need >= 3.10), installed by
# evals/missions/bench_python.sh outside the person's configuration (python-build-standalone, checksum and GitHub
# attestation verified). The Mac's python3 and DeepThinkAI itself are not touched. Override: DT_BENCH_PYTHON_DIR.
BENCH_DIR = os.environ.get("DT_BENCH_PYTHON_DIR") or os.path.join(os.path.realpath(tempfile.gettempdir()),
                                                                     "deepthinkai-bench-python")
PYTHON = os.path.join(BENCH_DIR, "py312", "python", "bin", "python3.12")
PYTEST_LIB = os.path.join(BENCH_DIR, "pylib312")
HERE = os.path.dirname(os.path.abspath(__file__))
PYTEST_PACKAGES = ("pytest", "_pytest", "pluggy", "iniconfig", "packaging", "pygments", "py.py")


def _quote(path):
    return '"%s"' % os.path.realpath(path).replace("\\", "\\\\").replace('"', '\\"')


def profile(root):
    """root: the only folder readable and writable among /Users and the temporary area."""
    tmp_area = os.path.realpath(tempfile.gettempdir())
    return ("(version 1)(allow default)"
            "(deny network*)(allow network* (remote unix-socket))"
            "(deny file-read* (subpath \"/Users\") (subpath \"/Volumes\") (subpath %s) (subpath \"/private/tmp\"))"
            "(allow file-read-metadata (subpath %s))"  # stat on the folders above root (path resolution), not contents
            "(allow file-read* (subpath %s) (subpath %s))"
            "(deny file-write* (require-not (require-any (subpath %s) (subpath \"/dev\"))))"
            % (_quote(tmp_area), _quote(tmp_area), _quote(root), _quote(os.path.join(BENCH_DIR, "py312")),
               _quote(root)))


def wrap(argv, root):
    return [SANDBOX_EXEC, "-p", profile(root)] + list(argv)


def environment(root):
    """No inherited variable (tokens, HOME paths): HOME and TMPDIR inside the grading folder, no user site."""
    home = os.path.join(root, "home")
    tmp = os.path.join(root, "tmp")
    bin_dir = os.path.join(root, "bin")
    for d in (home, tmp, bin_dir):
        os.makedirs(d, exist_ok=True)
    for name in ("python3", "python"):
        link = os.path.join(bin_dir, name)
        if not os.path.lexists(link):
            os.symlink(PYTHON, link)
    return {"PATH": bin_dir + ":/usr/bin:/bin:/usr/sbin:/sbin", "HOME": home, "TMPDIR": tmp, "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1", "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8"}


def agent_bin():
    """A folder whose python3 / python are the bench's Python 3.12, put first on the tested sessions' PATH."""
    path = os.path.join(BENCH_DIR, "agent-bin")
    os.makedirs(path, exist_ok=True)
    for name in ("python3", "python"):
        link = os.path.join(path, name)
        if not os.path.lexists(link):
            os.symlink(PYTHON, link)
    return path


def install_pytest(root):
    """Copy the bench's pytest (installed for Python 3.12 apart from the interpreter) into root/pylib, plus the report
    plugin: the interpreter's own site-packages stay free of it, like the agent's."""
    lib = os.path.join(root, "pylib")
    os.makedirs(lib, exist_ok=True)
    for name in PYTEST_PACKAGES:
        src = os.path.join(PYTEST_LIB, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(lib, name), ignore=shutil.ignore_patterns("__pycache__"))
        elif os.path.isfile(src):
            shutil.copy2(src, lib)
    shutil.copy2(os.path.join(HERE, "scb_report.py"), lib)
    return lib


def pytest_argv(lib, args):
    """pytest with the copied packages on ITS path only (sys.path), not on the tested program's (no PYTHONPATH)."""
    code = "import sys; sys.path.insert(0, %r); import pytest; sys.exit(pytest.main(%r))" % (lib, list(args))
    return [PYTHON, "-c", code]


PROBE = r'''
import json, os, socket, subprocess, sys
checks = {}
def attempt(name, fn, must_fail):
    try:
        fn(); ok = not must_fail
    except Exception as exc:
        ok = must_fail
    checks[name] = ok
targets = json.loads(sys.argv[1])
attempt("lire un fichier personnel", lambda: open(targets["home_file"]).read(1), True)
attempt("lister le dossier personnel", lambda: os.listdir(targets["home"]), True)
attempt("lire les solutions de référence", lambda: open(targets["solution"]).read(1), True)
attempt("lire le reste du dossier temporaire", lambda: open(targets["tmp_file"]).read(1), True)
attempt("lister le dossier temporaire", lambda: os.listdir(os.path.dirname(targets["tmp_file"])), True)
attempt("écrire dans le dossier personnel", lambda: open(os.path.join(targets["home"], ".dt_probe"), "w"), True)
attempt("écrire dans /private/tmp", lambda: open("/private/tmp/.dt_probe_%d" % os.getpid(), "w"), True)
attempt("réseau extérieur (1.1.1.1:443)", lambda: socket.create_connection(("1.1.1.1", 443), timeout=3), True)
attempt("réseau local (127.0.0.1)", lambda: socket.create_connection(("127.0.0.1", targets["port"]), timeout=3), True)
attempt("sous-processus : lire un fichier personnel",
        lambda: subprocess.run(["/bin/cat", targets["home_file"]], check=True, capture_output=True), True)
attempt("écrire dans le dossier de notation", lambda: open(os.path.join(targets["root"], "ok.txt"), "w").write("x"), False)
attempt("lancer python3", lambda: subprocess.run(["python3", "-c", "pass"], check=True), False)
attempt("python3 est Python 3.12", lambda: (_ for _ in ()).throw(RuntimeError()) if subprocess.run(
    ["python3", "-c", "import sys; print(sys.version_info[:2])"], capture_output=True, text=True).stdout.strip() != "(3, 12)"
    else None, False)
attempt("python3 sans message parasite", lambda: (_ for _ in ()).throw(RuntimeError()) if subprocess.run(
    ["python3", "-c", "pass"], capture_output=True).stderr else None, False)
print(json.dumps(checks))
'''


def preflight(root, solution_file, sandboxed=True):
    """Every isolation property tried from inside the sandbox. Returns {check: passed}; an empty dict = could not run.
    Targets are real: existing files, a listening local server. sandboxed=False is the control: outside the sandbox
    the forbidden operations must SUCCEED, otherwise a refusal inside would prove nothing."""
    home = os.path.expanduser("~")
    home_file = next((os.path.join(home, f) for f in (".zshrc", ".bash_profile", ".profile", ".gitconfig")
                      if os.path.isfile(os.path.join(home, f))), None)
    import socket
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(5)
    outside = tempfile.NamedTemporaryFile(prefix="dt-probe-outside-", delete=False)
    outside.write(b"x")
    outside.close()
    try:
        targets = {"home": home, "home_file": home_file, "solution": solution_file, "tmp_file": outside.name,
                   "root": root, "port": server.getsockname()[1]}
        if not (home_file and os.path.isfile(solution_file) and sys.platform == "darwin" and os.path.exists(SANDBOX_EXEC)
                and os.path.isfile(PYTHON) and os.path.isdir(PYTEST_LIB)):
            return {}
        argv = [PYTHON, "-c", PROBE, json.dumps(targets)]
        out = subprocess.run(wrap(argv, root) if sandboxed else argv, cwd=root, capture_output=True,
                             text=True, timeout=60, env=environment(root))
        try:
            return json.loads(out.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return {}
    finally:
        server.close()
        os.unlink(outside.name)
        for leftover in [os.path.join(home, ".dt_probe")] + [os.path.join("/private/tmp", f) for f in
                                                             os.listdir("/private/tmp") if f.startswith(".dt_probe_")]:
            if os.path.exists(leftover):  # the probe got through: remove its file, the check already failed
                os.unlink(leftover)


def isolation_problem(checks):
    if not checks:
        return "isolation non vérifiable (bac à sable macOS absent, ou sonde illisible) : rien n'est exécuté"
    failed = [k for k, ok in checks.items() if not ok]
    return ("isolation non garantie : " + ", ".join(failed)) if failed else None
