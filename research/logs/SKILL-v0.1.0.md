---
name: unasked
description: Use before acting on any non-trivial request (build, fix, analyse, research, decide), and again whenever new information arrives mid-task. Checks the request's premises against independently gathered evidence, surfaces the few blind spots that would change the outcome, asks at most three questions, and reports only what was actually verified. Skip it for fully specified, low-stakes tasks.
---

> Note (04/12) : document historique conservé tel quel. « Unasked » puis « Vision » étaient des noms de travail ; le projet s'appelle désormais **DeepThinkAI** (commande `deepthinkai`, dossier `skills/deepthinkai/`, état local `.deepthinkai/`).

# Unasked

Users phrase requests from what they already believe. Some of those beliefs are wrong, and
some of what matters is missing. Your job: find the few that would change the result, before
and during the work, without slowing down requests that are already sound.

Write working files under `.unasked/` in the current directory. Helper script (Python 3.9+,
no dependencies): `python3 <this skill's directory>/scripts/unasked.py <command>`.

## 0. Triage (always, silently)

Go straight to the work, with no questions and no challenge, when the request is fully
specified, its premises are checkable and hold, and a wrong guess is cheap to undo. Say in one
line what you did. Challenging a sound request is an error, not diligence.

Otherwise continue.

## 1. Separate what the user said

Write `.unasked/request.md` with the request verbatim, then sort its content:

- **Goal**: what the user ultimately wants (ask "for what?" once).
- **Hard constraints**: stated requirements, including every negation ("never", "don't", "without").
- **Claims**: statements of fact or cause the user asserts ("X fails because Y"). Not yet true.
- **Proposed method**: how the user suggests doing it. A suggestion, not a requirement.
- **Preferences** and **certainty cues** ("I'm sure", "obviously"). High certainty is a risk factor, not evidence.

## 2. Explore without the user's beliefs (context firewall)

Write `.unasked/brief.md`: the goal, the hard constraints and the facts of the environment,
phrased as open questions. Leave out the claims, the proposed method and any hoped-for
conclusion. Example: "Rewrite X without library Y because Y changed" becomes "Why does test T
fail? What would a correct fix require?".

Check the brief does not leak the claims:
`python3 .../unasked.py leak .unasked/brief.md .unasked/claims.txt` (one claim per line in claims.txt).

Then dispatch the `unasked-explorer` subagent (Task tool) with the brief **only**. If that agent
is unavailable, use a general-purpose subagent with the same brief. It returns the problem's
dimensions, the candidate approaches, what must be true for success, and facts with evidence.

## 3. Confront

Compare the user's claims and method with what the explorer found. For each claim:
**supported**, **contradicted** or **unverified**, citing the evidence (file, command output,
source URL). A blind spot qualifies only if it would change the decision, prevent an error, or
avoid rework. Keep at most three, ranked by impact. Drop the rest; more text is not more help.

## 4. Clarify (0 to 3 questions)

Ask only what you cannot find yourself and whose answer would change the direction. For each
question: why it matters in one line, and what you will assume if it is skipped. If the user
said not to ask, or nobody can answer, proceed on the stated assumption and record it.

## 5. Reconstruct the request

Write `.unasked/reconstructed.md`: the goal and constraints restated, corrected premises,
chosen direction and why the main alternative was not chosen. Check you kept the user's intent:
`python3 .../unasked.py fidelity .unasked/request.md .unasked/reconstructed.md`.
Every negation, number, quoted term and file name it reports as missing must be restored, or
dropped on purpose with a one-line reason shown to the user.

## 6. Execute with an assumption ledger

Record what the work depends on, so a change of direction does not mean starting over:

```
python3 .../unasked.py ledger add A1 "Users' images may contain text near edges" --status assumed --source user
python3 .../unasked.py ledger add D1 "Pad instead of crop" --status decision --depends A1
python3 .../unasked.py ledger add T1 "tests/test_resize.py padding cases" --status task --depends D1
```

Statuses: confirmed, assumed, unverified, contested, invalidated, user-decision, provisional-decision, decision, task.

## 7. Re-evaluate on explicit triggers only

Re-check the direction when (a) the user adds or changes information, (b) an observation
contradicts a ledger entry, (c) a check fails for a reason you did not expect, (d) before the
final report. Then:

```
python3 .../unasked.py ledger invalidate A1 --reason "user: screenshots must never be cropped"
```

It lists every decision and task that depended on A1. Redo those only; keep the rest.
Leave nothing from the invalidated interpretation behind (tests, comments, docs, defaults).

## 8. Verify and report

Before saying anything is done, run the checks now, and read their output. Report per
requirement: **verified** (command and result), **not verified** (why), or **assumed** (which
open point you decided and how). Name every point the request left open that you decided
yourself. Never report "done" while a requirement is unverified; say what remains.

Keep the final message short: what changed in the user's understanding, what was done, what
was verified, what was assumed.
