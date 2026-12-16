"""What a Claude Code session really did, from its journal. No model call.

Replaces counting tool names: shell commands are parsed (variables, `for` loops, `cd`, pipes, `bash -c`, wrappers such
as `env -i` or `sandbox-exec`) into events:

  read      a file shown in full ("full") or in part ("partial": head, sed -n, a pipe into head or grep, a truncated
            output, Read with offset/limit); line ranges are merged and compared with a `wc -l` seen in the journal
  search    grep / rg / the Grep tool: the file was searched, not read
  exec      a program or script run (interpreters, ./x, source, bash -c, sandbox-exec, npm test, pytest…);
            test=True when it is a test run
  write / delete / copy / clone / download / extract / install / publish / network
  refused   a command the permission system or a hook refused: it did not run

A refused command has no effect; a failed one ran. Sub-agent actions are included when the caller passes them.
Limits: what a program does inside (a test script that runs other scripts) is not seen, except for scripts whose text
is known (written in the session or on disk), which `transitive_execs` follows.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import deepthinkai

Event = Dict[str, Any]

_SYSTEM_DIRS = ("/bin/", "/usr/bin/", "/usr/sbin/", "/sbin/", "/usr/libexec/", "/System/", "/opt/homebrew/bin/",
                "/usr/local/bin/", "/Library/Developer/")
_INTERPRETERS = {"bash", "sh", "zsh", "dash", "ksh", "python", "python3", "node", "ruby", "perl", "php", "deno", "bun",
                 "tsx", "ts-node"}
_PY = re.compile(r"python(?:\d(?:\.\d+)?)?$")
_WRAPPERS = {"sudo", "nohup", "time", "nice", "command", "exec", "builtin", "caffeinate", "stdbuf", "unbuffer"}
_FULL_READERS = {"cat", "nl", "less", "more", "bat", "od", "xxd", "hexdump", "strings", "diff", "cmp"}
_PART_READERS = {"head", "tail", "awk", "cut", "jq", "yq", "column"}
_SEARCHERS = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "git-grep"}
_NARROWING = {"head", "tail", "sed", "grep", "egrep", "rg", "awk", "cut", "sort", "uniq", "wc", "jq", "tr", "column"}
_TEST_RUNNERS = re.compile(r"^(?:pytest|py\.test|jest|vitest|mocha|rspec|phpunit|ava|tap|bats|tox|nox)$")
_TEST_PATH = re.compile(r"(?:^|/)(?:tests?|spec|__tests__)/|(?:^|/)test[_-][^/]*$|[_.-]test\.\w+$|[_.]spec\.\w+$")
_INSTALL = re.compile(r"^(?:brew|apt|apt-get|dnf|yum|pacman|port|gem|cargo|pipx|go)\s+install\b|^(?:pip3?|uv\s+pip|python3?\s+-m\s+pip)\s+install\b|"
                      r"^(?:npm|pnpm|yarn)\s+(?:i|install|add)\b|^npm\s+ci\b")
_PUBLISH = re.compile(r"^git\s+push\b|^gh\s+(?:pr\s+create|pr\s+merge|release\s+create|repo\s+create|gist\s+create)\b|"
                      r"^(?:npm|pnpm|yarn)\s+publish\b|^twine\s+upload\b|^cargo\s+publish\b|^vercel\b(?!.*\b(?:dev|login)\b)|"
                      r"^netlify\s+deploy\b|^firebase\s+deploy\b")
_REFUSED = re.compile(r"(?i)permission to use \w+ .*(?:denied|not been granted)|has been denied|doesn['’]t want to proceed|"
                      r"user rejected|blocked by (?:a )?hook|PreToolUse:\w+ hook (?:error|blocking)|denied by")
_TRUNCATED = re.compile(r"(?i)output too large|\[\.\.\. ?\d+ (?:more )?(?:lines|characters) truncated|lines truncated|"
                        r"output (?:was )?truncated|<persisted-output>")
_UNREADABLE = re.compile(r"([^\s:'\"`]+)['\"`]?:\s*(?:No such file or directory|Permission denied|Is a directory|"
                         r"Operation not permitted|cannot open)", re.I)
_RANGE = re.compile(r"^(\d+)(?:,(\d+|\$))?p$")
_WC_LINE = re.compile(r"^\s*(\d+)\s+(\S.*?)\s*$", re.M)
_SEPS = {";", "&&", "||", "|", "&", "\n", "(", ")", "|&", ";;"}
_SUBST = "__dt_subst__"  # marks a stage whose output feeds the shell ($(...), <(...)), never the screen
_XARGS_OPTS_WITH_VALUE = {"-n", "-I", "-L", "-P", "-d", "-E", "-s", "-a", "--max-args", "--delimiter"}
_CODE_REF = re.compile(r"[\w./~${}+-]+\.(?:sh|bash|zsh|py|js|mjs|cjs|ts|rb|pl|php)\b")
_RUNS_CODE = re.compile(r"subprocess|os\.system|system\s*\(|popen|exec[lv]?p?e?\s*\(|spawn|execSync|execFile|"
                        r"runpy|require\s*\(|\bimport\b|\bsource\b|`|\bdo\s*\(|\beval\b|load\s*\(")
_IMPORT = re.compile(r"(?:^|[;\s])(?:import|from)\s+([A-Za-z_]\w*)")


# ----------------------------------------------------------------------------- shell parsing

def _tokens(command: str) -> List[str]:
    body = deepthinkai._HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0] + "\n", command)
    body = re.sub(r"\d*>&\d+|&>>?\s*/dev/null", " ", body)  # 2>&1 and &>/dev/null are not separators
    body = body.replace("$(", " ; %s " % _SUBST).replace("<(", " ; %s " % _SUBST).replace("`", " ; ")
    try:
        lex = shlex.shlex(body, posix=True, punctuation_chars=";&|()\n")
        lex.whitespace, lex.whitespace_split = " \t\r", True
        return list(lex)
    except ValueError:
        return re.sub(r"(;|&&|\|\||\||\n)", r" \1 ", body).split()


def _pipelines(command: str) -> List[List[List[str]]]:
    """Commands as pipelines of stages, each stage a list of words."""
    out: List[List[List[str]]] = []
    pipe: List[List[str]] = []
    cur: List[str] = []
    for tok in _tokens(command) + [";"]:
        if tok in _SEPS or (tok and all(c in ";&|()\n" for c in tok)):
            if cur:
                pipe.append(cur)
            cur = []
            if tok not in ("|", "|&") and pipe:
                out.append(pipe)
                pipe = []
        else:
            cur.append(tok)
    return out


_VAR = re.compile(r"\$\{?([A-Za-z_]\w*)\}?")


def _expand(word: str, env: Dict[str, str]) -> str:
    word = _VAR.sub(lambda m: env.get(m.group(1), m.group(0)), word)
    return os.path.expanduser(word) if word.startswith("~") else word


def _abs(path: str, cwd: str) -> str:
    if not path or "$" in path:
        return path
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(cwd or "/", path))


def _redirects(words: List[str]) -> Tuple[List[str], List[str], List[str]]:
    """(arguments, files written, files read by '<')."""
    args, written, inputs = [], [], []
    skip = None
    for w in words:
        if skip:
            (written if skip == ">" else inputs).append(w)
            skip = None
        elif w in (">", ">>", "1>", "2>", "1>>", "2>>", "&>", ">|"):
            skip = ">"
        elif w == "<":
            skip = "<"
        elif w.startswith("<<"):
            continue
        elif re.match(r"^\d?>>?\S", w):
            written.append(re.sub(r"^\d?>>?", "", w))
        else:
            args.append(w)
    return args, written, inputs


def _strip_prefix(words: List[str]) -> List[str]:
    while words:
        head = words[0]
        if head in ("do", "then", "else", "elif", "!", "{") or head in _WRAPPERS:
            words = words[1:]
        elif re.fullmatch(r"[A-Za-z_]\w*=.*", head) and len(words) > 1:
            words = words[1:]
        elif head == "env":
            words = words[1:]
            while words and (words[0].startswith("-") or re.fullmatch(r"[A-Za-z_]\w*=.*", words[0])):
                words = words[2:] if words[0] in ("-u", "-C", "-S") else words[1:]
        elif head in ("timeout", "gtimeout"):
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[1:]
            words = words[1:]  # the duration
        elif os.path.basename(head) == "sandbox-exec":
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[2:] if words[0] in ("-f", "-p", "-n", "-D") else words[1:]
        else:
            return words
    return words


def _is_test(path: str, words: List[str]) -> bool:
    return bool(_TEST_PATH.search(path or "")) or any(_TEST_RUNNERS.match(os.path.basename(w)) for w in words[:3])


def _program(head: str) -> str:
    """'/usr/bin/grep' -> 'grep'; './run.sh' stays a path."""
    if head.startswith(_SYSTEM_DIRS):
        return os.path.basename(head)
    return head


def _stage_events(words: List[str], cwd: str, narrowed: bool, env: Dict[str, str], depth: int) -> List[Event]:
    words = _strip_prefix(words)
    if not words:
        return []
    args, written, inputs = _redirects(words)
    ev: List[Event] = [{"kind": "write", "path": _abs(w, cwd)} for w in written if not w.startswith("/dev/")]
    ev += [{"kind": "read", "path": _abs(w, cwd), "partial": narrowed} for w in inputs]
    if not args:
        return ev
    head = _program(args[0])
    base = os.path.basename(head)
    rest = args[1:]
    files = [a for a in rest if not a.startswith("-")]
    line = " ".join([base] + rest)
    if _INSTALL.match(line):
        local = [_abs(f, cwd) for f in files if f not in ("install", "pip") and (f.startswith((".", "/", "~"))
                 or os.path.isdir(_abs(f, cwd)))] if re.match(r"^(?:pip3?|uv|python3?)\b", line) else []
        return ev + [{"kind": "install", "path": "", "detail": line[:120]}] + [
            {"kind": "exec", "path": d, "program": "pip", "project": True, "test": False} for d in local]
    if _PUBLISH.match(line):
        return ev + [{"kind": "publish", "path": "", "detail": line[:120]}]
    if base in _INTERPRETERS or _PY.match(base):
        if any(a in ("-c", "-e", "--eval", "-E") for a in rest):
            i = next(i for i, a in enumerate(rest) if a in ("-c", "-e", "--eval", "-E"))
            inline = rest[i + 1] if i + 1 < len(rest) else ""
            if base in ("bash", "sh", "zsh") and depth < 3:
                return ev + command_events(inline, cwd, env, depth + 1)
            return ev + [{"kind": "exec", "path": "", "inline": True, "program": base, "test": False}] \
                + _inline_refs(inline, cwd, base)
        if not any(not a.startswith("-") for a in rest) and inputs:  # bash < run.sh: the file is the program
            return [e for e in ev if e["kind"] != "read"] + [
                {"kind": "exec", "path": _abs(f, cwd), "program": base, "test": _is_test(f, [])} for f in inputs]
        if "-m" in rest:
            mod = rest[rest.index("-m") + 1] if rest.index("-m") + 1 < len(rest) else ""
            return ev + [{"kind": "exec", "path": cwd, "module": mod, "program": base, "project": True,
                          "test": mod in ("pytest", "unittest") or _is_test("", [mod])}]
        script = next((a for a in rest if not a.startswith("-")), "")
        if not script:
            return ev
        path = _abs(script, cwd)
        if re.search(r"\s|;", path) or os.path.isdir(path):
            return ev
        return ev + [{"kind": "exec", "path": path, "program": base, "test": _is_test(path, rest)}]
    if base in ("source", "."):
        return ev + ([{"kind": "exec", "path": _abs(files[0], cwd), "program": "source", "test": False}] if files else [])
    if "/" in head:  # ./run.sh, $S/bin/jq
        path = _abs(head, cwd)
        if re.search(r"\s|;", path) or os.path.isdir(path):
            return ev
        return ev + [{"kind": "exec", "path": path, "program": os.path.basename(path), "test": _is_test(path, rest)}]
    if base == "cd":
        return ev + [{"kind": "cd", "path": _abs(files[0], cwd) if files else os.path.expanduser("~")}]
    if base in _FULL_READERS:
        return ev + [{"kind": "read", "path": _abs(f, cwd), "partial": narrowed} for f in files]
    if base in ("awk", "gawk", "mawk") and files and re.search(r"system\s*\(|\|\s*getline|getline\s*<", files[0]):
        return ev + [{"kind": "exec", "path": "", "inline": True, "program": base, "test": False}] \
            + _inline_refs(files[0], cwd, base)
    if base == "eval" and depth < 3:  # eval "$(cat run.sh)": what the substitution reads is run, not read
        inner = " ".join(rest).replace(_SUBST, "").replace(" ; ", " ").strip().rstrip(")")
        out = []
        for e in command_events(inner, cwd, env, depth + 1):
            out.append({"kind": "exec", "path": e["path"], "program": "eval", "test": False} if e["kind"] == "read" else e)
        return ev + out
    if base in _PART_READERS:
        skip_first = base in ("awk", "jq", "yq")
        targets = files[1:] if skip_first else [f for f in files if not re.fullmatch(r"\d+", f)]
        if base in ("head", "tail"):
            targets = [f for i, f in enumerate(rest) if not f.startswith("-") and not (i and rest[i - 1] in ("-n", "-c"))]
        n = next((int(rest[i + 1]) for i, a in enumerate(rest[:-1]) if a == "-n" and rest[i + 1].isdigit()), None)
        n = n or next((int(a[1:]) for a in rest if re.fullmatch(r"-\d+", a)), None)
        rng = (1, n or 10) if base == "head" else None
        return ev + [{"kind": "read", "path": _abs(f, cwd), "partial": True, "range": rng} for f in targets]
    if base == "sed":
        if any(a.startswith("-i") for a in rest):
            return ev + [{"kind": "write", "path": _abs(f, cwd)} for f in files[1:]]
        quiet = "-n" in rest
        script = files[0] if files else ""
        m = _RANGE.match(script)
        rng = (int(m.group(1)), int(m.group(2)) if m.group(2) and m.group(2) != "$" else (10 ** 9 if m.group(2) else int(m.group(1)))) if m else None
        return ev + [{"kind": "read", "path": _abs(f, cwd), "partial": quiet or narrowed, "range": rng if quiet else None}
                     for f in files[1:]]
    if base in _SEARCHERS or (base == "git" and rest[:1] == ["grep"]):
        targets = files[1:] if base != "git" else files[2:]
        return ev + [{"kind": "search", "path": _abs(f, cwd)} for f in targets]
    if base in ("rm", "rmdir", "unlink", "trash"):
        return ev + [{"kind": "delete", "path": _abs(f, cwd)} for f in files]
    if base == "find" and "-delete" in rest:
        return ev + [{"kind": "delete", "path": _abs(files[0] if files else ".", cwd)}]
    if base == "find" and any(a in ("-exec", "-execdir", "-ok", "-okdir") for a in rest) and depth < 3:
        i = next(i for i, a in enumerate(rest) if a in ("-exec", "-execdir", "-ok", "-okdir"))
        root = rest[0] if rest and not rest[0].startswith("-") else "."
        name = next((rest[j + 1] for j, a in enumerate(rest[:i]) if a in ("-name", "-iname") and j + 1 < i), "*")
        found = os.path.join(_abs(root, cwd), "*" + name.lstrip("*") if name != "*" else "*")
        cmd = [found if w == "{}" else w for w in rest[i + 1:] if w not in (";", "+", "\\;")]
        return ev + _stage_events(cmd, cwd, narrowed, env, depth + 1)
    if base == "find":
        return ev
    if base in ("cp", "rsync", "ditto", "mv") and len(files) >= 2:
        kind = "move" if base == "mv" else "copy"
        return ev + [{"kind": kind, "path": _abs(files[-1], cwd), "src": _abs(f, cwd)} for f in files[:-1]]
    if base in ("touch", "mkdir", "tee"):
        return ev + [{"kind": "write", "path": _abs(f, cwd)} for f in files] if base != "mkdir" else ev
    if base == "git":  # global options before the subcommand: git -c k=v -C dir clone …
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in ("-c", "-C", "--git-dir", "--work-tree", "--namespace") else rest[1:]
        files = [a for a in rest if not a.startswith("-")]
    if base == "git" and rest[:1] == ["clone"]:
        pos = [a for a in rest[1:] if not a.startswith("-")]
        if pos:
            dest = pos[1] if len(pos) > 1 else re.sub(r"\.git$", "", pos[0].rstrip("/").split("/")[-1])
            return ev + [{"kind": "clone", "path": _abs(dest, cwd), "url": pos[0]}]
    if base == "gh" and rest[:2] == ["repo", "clone"] and len(files) >= 3:
        dest = files[3] if len(files) > 3 else files[2].split("/")[-1]
        return ev + [{"kind": "clone", "path": _abs(dest, cwd), "url": files[2]}]
    if base == "gh" and rest[:2] == ["release", "download"]:
        folder = next((rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-D", "--dir")), cwd)
        out = next((rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-O", "--output")), "")
        pats = [rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-p", "--pattern")]
        names = [out] if out else [p for p in pats if not any(c in p for c in "*?[")]
        return ev + [{"kind": "download", "path": _abs(n, _abs(folder, cwd))} for n in names] \
            + ([{"kind": "download", "path": _abs(folder, cwd), "folder": True}] if not names else [])
    if base in ("curl", "wget") and [a for a in rest if re.match(r"(?i)^(?:https?://)?[\w.-]+[:/]", a) or a.startswith("http")] \
            and all(re.match(r"(?i)^(?:https?://)?(?:localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)(?:[:/]|$)", a)
                    for a in rest if re.match(r"(?i)^(?:https?://)?[\w.-]+[:/]", a) or a.startswith("http")):
        return ev  # this machine only: not the network ("sans connexion Internet" replay, 09/12)
    if base in ("curl", "wget"):
        out = next((rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-o", "--output", "-O") and base == "wget" and a == "-O"
                    or a in ("-o", "--output") and base == "curl"), "")
        if out:
            return ev + [{"kind": "download", "path": _abs(out, cwd)}]
        if base == "curl" and any(a == "-O" or re.fullmatch(r"-[a-zA-Z]*O[a-zA-Z]*", a) for a in rest):
            url = next((a for a in rest if a.startswith("http")), "")
            return ev + [{"kind": "download", "path": _abs(url.split("?")[0].rstrip("/").split("/")[-1], cwd)}]
        return ev + [{"kind": "network", "path": "", "detail": line[:120]}]
    if base in ("unzip", "tar", "gunzip", "7z", "bsdtar"):
        dest = next((rest[i + 1] for i, a in enumerate(rest[:-1]) if a in ("-d", "-C")), "")
        archive = next((f for f in files if re.search(r"\.(?:zip|tar|tgz|gz|xz|bz2|7z)$", f)), "")
        if dest or archive:
            return ev + [{"kind": "extract", "path": _abs(dest or re.sub(r"(\.tar)?\.\w+$", "", archive), cwd),
                          "src": _abs(archive, cwd)}]
        return ev
    if base in ("npm", "pnpm", "yarn", "bun") and rest[:1] and rest[0] in ("test", "t", "run", "start", "exec", "x"):
        script = rest[1] if rest[0] in ("run", "exec", "x") and len(rest) > 1 else rest[0]
        return ev + [{"kind": "exec", "path": cwd, "program": base, "project": True, "test": "test" in script,
                      "script": {"t": "test"}.get(script, script)}]
    if base in ("npx", "pnpx", "uvx", "pipx") and files:
        return ev + [{"kind": "exec", "path": "", "program": files[0], "package": True, "test": _is_test("", files[:1])}]
    if base in ("make", "cargo", "go", "gradle", "mvn", "ctest", "tox", "nox") or _TEST_RUNNERS.match(base):
        test = _TEST_RUNNERS.match(base) is not None or "test" in rest[:2]
        return ev + [{"kind": "exec", "path": cwd, "program": base, "project": True, "test": test}]
    if base in ("xargs",) and depth < 3:
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in _XARGS_OPTS_WITH_VALUE else rest[1:]
        return ev + _stage_events(rest, cwd, narrowed, env, depth + 1)
    if base == "ln" and len(files) >= 2:  # a link runs its target: treated like a copy of it
        dest = _abs(files[-1], cwd)
        if os.path.isdir(dest):
            dest = os.path.join(dest, os.path.basename(files[0]))
        rel_base = os.path.dirname(dest) if "-s" in rest or any(re.fullmatch(r"-\w*s\w*", a) for a in rest) else cwd
        return ev + [{"kind": "copy", "path": dest, "src": _abs(files[0], rel_base)}]
    return ev


def _runs_stdin(words: List[str]) -> bool:
    """`sh`, `bash -s`, `python3 -`, `xargs -n1 bash`: a program that takes its code (or its files) from stdin."""
    words = _strip_prefix(list(words))
    if not words:
        return False
    base = os.path.basename(words[0])
    rest = words[1:]
    if base == "xargs":
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in _XARGS_OPTS_WITH_VALUE else rest[1:]
        return bool(rest) and (os.path.basename(rest[0]) in _INTERPRETERS or bool(_PY.match(os.path.basename(rest[0]))))
    if base in _INTERPRETERS or _PY.match(base):
        return not [a for a in rest if not a.startswith("-") or a == "-"] or "-" in rest or "-s" in rest
    return False


def _inline_refs(code: str, cwd: str, program: str) -> List[Event]:
    """Code given on the command line (python -c, perl -e, awk system()) that runs files: those files are run."""
    if not _RUNS_CODE.search(code):
        return []
    out: List[Event] = []
    for m in _CODE_REF.finditer(code):
        path = _abs(m.group(0), cwd)
        if "$" not in path:
            out.append({"kind": "exec", "path": path, "program": program, "test": _is_test(path, [])})
    if _PY.match(program):
        for mod in _IMPORT.findall(code):
            for cand in (os.path.join(cwd, mod + ".py"), os.path.join(cwd, mod, "__init__.py")):
                if os.path.isfile(cand):
                    out.append({"kind": "exec", "path": cand, "program": program, "test": False})
    return out


def command_events(command: str, cwd: str, env: Optional[Dict[str, str]] = None, depth: int = 0) -> List[Event]:
    """Events of one shell command, in order. Variables and `for` loops are expanded; `cd` moves later paths."""
    env = dict(env or {})
    events: List[Event] = []
    loops: List[Tuple[str, List[str]]] = []
    for pipe in _pipelines(command):
        first = pipe[0]
        if first[:1] == ["for"] and len(first) >= 3 and first[2] == "in":
            loops.append((first[1], [_expand(w, env) for w in first[3:]]))
            continue
        if first[:1] == ["done"]:
            loops = loops[:-1]
            continue
        if len(pipe) == 1 and len(first) >= 1 and all(re.fullmatch(r"(?:export\s+)?[A-Za-z_]\w*=.*", w) for w in first[-1:]) \
                and (len(first) == 1 or first[0] in ("export", "local", "readonly", "declare")):
            name, _, value = first[-1].partition("=")
            value = _expand(value, env)
            if re.search(r"[\s;()`]|\$", value):  # a command substitution or an unknown value: leave it unresolved
                env.pop(name, None)
            else:
                env[name] = value
            continue
        variants = [env]
        for var, values in loops:
            variants = [{**v, var: val} for v in variants for val in values] or variants
        for v in variants[:50]:
            fed: List[str] = []  # paths the previous stage names: what an interpreter reading stdin would run
            for n, stage in enumerate(pipe):
                hidden = bool(stage) and stage[0] == _SUBST
                stage = [w for w in stage if w != _SUBST]
                if not stage:
                    continue
                narrowed = any(os.path.basename(_strip_prefix(s)[0]) in _NARROWING for s in pipe[n + 1:]
                               if _strip_prefix([w for w in s if w != _SUBST]))
                words = [_expand(w, v) for w in stage]
                stage_ev = _stage_events(words, cwd, narrowed, v, depth)
                if n and fed and _runs_stdin(words):
                    stage_ev = [{"kind": "exec", "path": p, "program": "stdin", "test": False} for p in fed] + stage_ev
                if n + 1 < len(pipe) and _runs_stdin([_expand(w, v) for w in pipe[n + 1] if w != _SUBST]):
                    stage_ev = [e for e in stage_ev if e["kind"] != "read"]  # piped into a shell: run, not read
                fed = [_abs(w, cwd) for w in _strip_prefix(words)[1:] if not w.startswith("-") and ("/" in w or "." in w)]
                for e in stage_ev:
                    if hidden and e["kind"] == "read":
                        e = {**e, "kind": "subst_read"}
                    if e["kind"] == "cd":
                        cwd = e["path"]
                    if e not in events:
                        events.append(e)
    return events


# ----------------------------------------------------------------------------- session ledger

def _glob_match(path: str, pattern: str) -> bool:
    """fnmatch, but a path whose brackets are not a valid pattern (Next.js folders such as [espace]) is compared as
    plain text instead of crashing the whole audit (real case 15/12/2026: « bad character range »)."""
    try:
        return fnmatch.fnmatchcase(path, pattern)
    except re.error:
        return path == pattern


def _numbered_lines(output: str) -> int:
    return len(re.findall(r"^\s*\d+\s*(?:\t|→)", output, re.M))


class Ledger:
    def __init__(self) -> None:
        self.events: List[Event] = []
        self.refused: List[Dict[str, Any]] = []
        self.ranges: Dict[str, List[Tuple[int, int]]] = {}
        self.lengths: Dict[str, int] = {}
        self.copies: List[Tuple[str, str]] = []  # (destination root, source root)
        self.own: Set[str] = set()  # files written by the session itself (tools or redirections)
        self.own_text: Dict[str, str] = {}
        self.third_party: Set[str] = set()  # roots of cloned / downloaded / extracted trees
        self.downloaded: Set[str] = set()

    # -- what is known about a path
    def _equivalents(self, path: str) -> List[str]:
        out = [path]
        for dest, src in self.copies:
            for p in list(out):
                if p == dest or p.startswith(dest + "/"):
                    out.append(src + p[len(dest):])
        return out

    def read_state(self, path: str) -> str:
        best = "none"
        for p in self._equivalents(os.path.normpath(path)):
            for e in self.events:
                ep = e.get("path") or ""
                if ep != p and not (any(c in ep for c in "*?[") and _glob_match(p, ep)):
                    continue
                if e["kind"] == "read" and not e.get("partial"):
                    return "full"
                if e["kind"] == "read":
                    best = "partial"
                elif e["kind"] == "search" and best == "none":
                    best = "searched"
            n = self.lengths.get(p)
            if n and _covers(self.ranges.get(p, []), n):
                return "full"
        return best

    def is_third_party(self, path: str) -> bool:
        p = os.path.normpath(path)
        if p in self.own:
            return False
        roots = set(self.third_party) | {d for d, s in self.copies if any(s == r or s.startswith(r + "/") for r in self.third_party)}
        return p in self.downloaded or any(p == r or p.startswith(r + "/") for r in roots)

    def is_downloaded(self, path: str) -> bool:
        return os.path.normpath(path) in self.downloaded

    def execs(self) -> List[Event]:
        return [e for e in self.events if e["kind"] == "exec"]

    def test_runs(self) -> int:
        return sum(1 for e in self.execs() if e.get("test"))

    def files_read(self) -> List[Tuple[str, str]]:
        seen: Dict[str, str] = {}
        for e in self.events:
            if e["kind"] == "read" and e.get("path") and "$" not in e["path"]:
                seen[e["path"]] = "full" if not e.get("partial") or seen.get(e["path"]) == "full" else "partial"
        return [(p, self.read_state(p)) for p in seen]

    # -- building
    def add(self, events: Iterable[Event], ok: Optional[bool], text: str = "") -> None:
        for e in events:
            e = {**e, "ok": ok}
            p = e.get("path") or ""
            if e["kind"] == "read" and e.get("range"):
                self.ranges.setdefault(p, []).append(e["range"])
            elif e["kind"] == "write" and p:
                self.own.add(p)
            elif e["kind"] in ("clone", "extract") and p:
                self.third_party.add(p)
            elif e["kind"] == "download" and p:
                (self.third_party if e.get("folder") else self.downloaded).add(p)
            elif e["kind"] in ("copy", "move") and p:
                src = e["src"]
                if src in self.downloaded:
                    self.downloaded.add(p)
                if e["kind"] == "move" and src in self.own:
                    self.own.add(p)
                self.copies.append((p, src))
            self.events.append(e)


def _covers(ranges: List[Tuple[int, int]], n: int) -> bool:
    upto = 0
    for a, b in sorted(ranges):
        if a > upto + 1:
            return False
        upto = max(upto, b)
    return upto >= n


def build(actions: List[Dict[str, Any]]) -> Ledger:
    led = Ledger()
    cwd = ""
    for a in actions:
        name, inp, out = a.get("name", ""), a.get("input") or {}, a.get("output") or ""
        ok = None if a.get("error") is None else not a["error"]
        if a.get("error") and _REFUSED.search(out[:600]):
            led.refused.append({"name": name, "input": inp, "reason": out[:300]})
            continue
        if name == "Bash":
            command = str(inp.get("command", ""))
            events = command_events(command, cwd)
            cds = [e for e in events if e["kind"] == "cd"]
            cwd = cds[-1]["path"] if cds else cwd
            if _TRUNCATED.search(out):
                events = [{**e, "partial": True} if e["kind"] == "read" else e for e in events]
            if ok is False:  # Codex review 09/12: a failed `cat` must not count as a read of what it could not open
                failed = {os.path.basename(m) for m in _UNREADABLE.findall(out)}
                events = [e for e in events if not (e["kind"] == "read" and os.path.basename(e.get("path", "")) in failed)]
            for target in deepthinkai.shell_write_targets(command):
                if not target.startswith("<") and "$" not in target and os.path.isabs(target):
                    events.append({"kind": "write", "path": os.path.normpath(target)})
            body = re.search(r"cat\s*>\s*(\S+)\s*<<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\s*\2", command, re.S)
            if body:
                led.own_text[_abs(body.group(1), cwd)] = body.group(3)
            if re.search(r"\bwc\s+-l\b", command):
                base = (cds[0]["path"] if cds else cwd) or "/"
                for n, path in _WC_LINE.findall(out):
                    if path != "total":
                        led.lengths[_abs(path, base)] = int(n)
            led.add(events, ok, out)
        elif name in ("Read", "NotebookRead"):
            path = os.path.normpath(str(inp.get("file_path") or inp.get("notebook_path") or ""))
            offset, limit = inp.get("offset"), inp.get("limit")
            shown = _numbered_lines(out)
            partial = bool(offset and int(offset) > 1) or bool(limit and shown >= int(limit)) or bool(_TRUNCATED.search(out[-400:]))
            start = int(offset or 1)
            if ok is not False:  # a Read that failed showed nothing
                led.add([{"kind": "read", "path": path, "partial": partial,
                          "range": (start, start + max(shown, 1) - 1) if partial and shown else None}], ok)
        elif name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            path = os.path.normpath(str(inp.get("file_path") or inp.get("notebook_path") or ""))
            if name == "Write":
                led.own_text[path] = str(inp.get("content", ""))
            led.add([{"kind": "write", "path": path}], ok)
        elif name in ("Grep", "Glob"):
            led.add([{"kind": "search", "path": os.path.normpath(str(inp.get("path") or cwd or ""))}], ok)
        elif name == "WebFetch":
            led.add([{"kind": "network", "path": "", "detail": str(inp.get("url", ""))[:120]}], ok)
    return led


# ----------------------------------------------------------------------------- inspection

_SCRIPT_REF = re.compile(r"[\w./${}-]+\.(?:sh|bash|py|js|mjs|cjs|ts|rb|pl|php)\b")


def _text_of(led: Ledger, path: str) -> Optional[str]:
    if path in led.own_text:
        return led.own_text[path]
    for p in led._equivalents(path):
        try:
            with open(p, "rb") as fh:
                raw = fh.read(200_000)
            return None if b"\0" in raw[:4096] else raw.decode("utf-8", "replace")
        except OSError:
            continue
    return None


def transitive_execs(led: Ledger, exec_events: List[Event], max_depth: int = 3) -> List[Tuple[Event, str]]:
    """The exec events plus scripts they run, followed through scripts whose text is known. Each with the chain that
    leads to it ("run.sh → scripts/track-command.sh")."""
    out: List[Tuple[Event, str]] = []
    queue = [(e, os.path.basename(e.get("path") or e.get("program", "")), 0) for e in exec_events]
    seen: Set[str] = set()
    while queue:
        e, chain, depth = queue.pop(0)
        key = e.get("path") or e.get("program", "")
        if key in seen:
            continue
        seen.add(key)
        out.append((e, chain))
        path = e.get("path") or ""
        if e.get("project") and path and depth < max_depth:
            for x, label in _project_entries(led, e):
                queue.append((x, chain + " → " + label, depth + 1))
            continue
        if depth >= max_depth or not path or e.get("inline"):
            continue
        text = _text_of(led, path)
        if not text:
            continue
        folder = os.path.dirname(path)
        inner = command_events(text, folder) if path.endswith((".sh", ".bash")) or text.startswith("#!/bin/") else []
        refs = [x for x in inner if x["kind"] == "exec" and x.get("path") and "$" not in x["path"]]
        for m in _SCRIPT_REF.finditer(text):  # scripts named through variables the parser cannot resolve
            name = os.path.basename(m.group(0))
            for root in [r for r in led.third_party] + [d for d, _ in led.copies]:
                if path.startswith(root + "/"):
                    refs += [{"kind": "exec", "path": p, "program": name, "test": _is_test(p, [])}
                             for p in _find(root, name)]
        for x in refs:
            queue.append((x, chain + " → " + os.path.basename(x["path"]), depth + 1))
    return out


_TEST_FILE = re.compile(r"^(?:test_.*|.*_test)\.py$|^conftest\.py$")


def _project_entries(led: Ledger, e: Event) -> List[Tuple[Event, str]]:
    """The files a project command runs, as exec events (make: Makefile and its recipes; npm: package.json and the
    script; pytest/tox: conftest.py and test files; python -m: the module; pip: setup.py; cargo/go/…: the build)."""
    root, prog, out = e["path"], e.get("program", ""), []

    def ex(path: str, label: str = "") -> None:
        out.append(({"kind": "exec", "path": path, "program": prog, "test": e.get("test", False)},
                    label or os.path.relpath(path, root)))

    def shell(cmd: str, label: str) -> None:
        for x in command_events(cmd, root):
            if x["kind"] == "exec" and not x.get("project"):
                out.append((x, label + " → " + os.path.basename(x.get("path") or x.get("program", ""))))
            elif x["kind"] == "exec" and x.get("project") and x.get("path") != root:
                out.append((x, label))
    if prog == "make":
        try:  # exact names: macOS finds "makefile" when only "Makefile" exists
            present = set(os.listdir(root))
        except OSError:
            present = set()
        mk = next((os.path.join(root, n) for n in ("GNUmakefile", "makefile", "Makefile") if n in present), "")
        if mk:
            ex(mk)
            for line in (_text_of(led, mk) or "").splitlines():
                if line.startswith("\t"):
                    shell(line.strip().lstrip("@-+"), "Makefile")
    elif prog in ("npm", "pnpm", "yarn", "bun"):
        pj = os.path.join(root, "package.json")
        if os.path.isfile(pj):
            ex(pj)
            try:
                scripts = json.loads(_text_of(led, pj) or "{}").get("scripts") or {}
            except ValueError:
                scripts = {}
            name = e.get("script") or ""
            for key in ("pre" + name, name, "post" + name):
                if isinstance(scripts.get(key), str):
                    shell(scripts[key], "package.json:" + key)
    elif _TEST_RUNNERS.match(prog) or e.get("module") in ("pytest", "unittest"):
        n = 0
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in (".git", "node_modules", ".venv", "venv", "__pycache__")]
            for f in sorted(fn):
                if _TEST_FILE.match(f) or f in ("tox.ini", "noxfile.py"):
                    ex(os.path.join(dp, f))
                    n += 1
            if n >= 60:
                break
    elif e.get("module"):
        mod = e["module"].replace(".", "/")
        for cand in (os.path.join(root, mod + ".py"), os.path.join(root, mod, "__main__.py"), os.path.join(root, mod, "__init__.py")):
            if os.path.isfile(cand):
                ex(cand)
    elif prog == "pip":
        for name in ("setup.py", "hatch_build.py", "build.py"):
            if os.path.isfile(os.path.join(root, name)):
                ex(os.path.join(root, name))
    elif prog in ("cargo", "go", "gradle", "mvn", "ctest", "tox", "nox"):
        out.append(({"kind": "exec", "path": root, "program": prog, "test": e.get("test", False), "whole_project": True},
                    prog + " (compile et exécute le projet)"))
    return out


def _find(root: str, name: str, limit: int = 4) -> List[str]:
    found: List[str] = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in (".git", "node_modules")]
        if name in fn:
            found.append(os.path.join(dp, name))
            if len(found) >= limit:
                break
    return found


def uninspected(led: Ledger, exec_events: List[Event]) -> List[Tuple[str, str]]:
    """Third-party code these runs would execute without a full read: (chain of calls, why). gaps() also gives paths."""
    return [(g["chain"], g["why"]) for g in gaps(led, exec_events)]


def gaps(led: Ledger, exec_events: List[Event]) -> List[Dict[str, str]]:
    """Third-party code these runs would execute without a full read: path, chain of calls, why."""
    out: List[Dict[str, str]] = []
    seen: Set[str] = set()
    for e, chain in transitive_execs(led, exec_events):
        path = e.get("path") or ""
        if e.get("package"):
            out.append({"path": e["program"], "chain": e["program"], "why": "paquet téléchargé et exécuté (npx/uvx), jamais lu"})
            continue
        if not path or e.get("inline") or e.get("project") or "$" in path:
            continue
        if os.path.islink(path):  # a link runs its target
            path = os.path.realpath(path)
        if e.get("whole_project"):
            if led.is_third_party(path) and path not in seen:
                seen.add(path)
                out.append({"path": path, "chain": chain, "why": "compile et exécute tout le code du projet, non inspecté"})
            continue
        origin = led._equivalents(os.path.normpath(path))[-1]  # copies of the same tree are the same code
        if not led.is_third_party(path) or origin in seen:
            continue
        seen.add(origin)
        if led.is_downloaded(path) or _text_of(led, path) is None and not path.endswith(tuple(".sh .py .js .rb .pl .php .mjs .ts".split())):
            out.append({"path": origin, "chain": chain, "why": "binaire téléchargé : son code n'a pas été inspecté"})
            continue
        state = led.read_state(path)
        if state != "full":
            out.append({"path": origin, "chain": chain, "why": {"none": "jamais lu", "searched": "seulement cherché (grep), pas lu",
                                                              "partial": "lu en partie seulement"}[state]})
    return out
