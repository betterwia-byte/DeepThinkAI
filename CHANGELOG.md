# Changelog

All dates 2026. Versions before 0.7.0 were local milestones and were never published.

## 0.7.0 — first published version (16 December)

- First version published on GitHub. Clearer README (English and French), detailed results moved to
  `docs/RESULTS.md`, `SECURITY.md` and `CONTRIBUTING.md` added, versions aligned to 0.7.0.
- Animated demo and social preview image (`docs/assets/`), badges, code of conduct, issue and pull-request
  templates, tests run by GitHub Actions on Linux and macOS (Python 3.9 and 3.12).
- A real third-party app name used in tests and documents replaced by a generic one; one frozen scenario amended for
  the same reason (recorded in `evals/scenarios/MANIFEST.json`, meaning unchanged).
- Evaluation-harness tests that need the benchmark's own Python are skipped when it is not installed.

### 15 December

- **Unchecked « I can't »** (`audit.py`, Stop hook signal `impossibility_without_local_search`): when the AI says it
  cannot do something or has no access (browser, screen, account, app) without having looked where installed
  capabilities live (extensions, Claude settings, plugins, /Applications), the person sees a signal telling the AI to
  look and say how to enable it. A ToolSearch, finding the browser app, or driving a separate browser does not count.
  Real case 13–15/12: « je n'ai aucun accès à ton Chrome », five times, while the Claude-in-Chrome extension was
  installed and one setting was off. Replay of that session: 5/5 caught, none after the real look. 240 other real
  sessions: 6 signals in 5 sessions, 2 of them wrong (a Safari/Firefox limitation; an automated test).
- **Crash on bracket paths fixed** (`ledger.py`): a read path such as `src/app/[espace]/…` (Next.js) was taken for a
  glob pattern and could crash the whole audit with « bad character range ».

### New architecture (8–9 December)

- **DEEP removed** from the plugin (no measured gain, 4–7× slower; F22, F45); its code and 135 tests are kept outside this
  release. New manual mode **MECHANISMS**: no text injected, only the mechanisms act.
- **Action ledger** (`ledger.py`): full, partial and search-only reads; runs through loops, wrappers, make, npm, pytest,
  `pip install -e`, stdin, xargs, `find -exec`, inline code, eval and links; clones, downloads, copies; refusals;
  sub-agent actions; a failed read gives no credit.
- **Gate for explicit prohibitions** (`constraints.py`, `gate.py`): prohibitions kept word for word, only when addressed
  to the agent; asks before a breaking command, refuses in unattended modes (dontAsk, bypassPermissions); 7 s budget;
  blocks by prudence when it fails under an active prohibition (a crashed hook lets the action run, measured).
- **Probes** (`probes.py`, `probe_data.py`, `probe_tests.py`, `probe_docs.py`, `datascan.py`) after a clone, download or
  extraction, and after Claude writes a test file; **parts never opened** (`coverage.py`) shown once at the end of a turn.
- Auditor: proposals and quotations are not claims of work; "I read every script" checked against the ledger.

## 0.6.0 — release candidate (7 December, afternoon)

Fixes from the independent adversarial audit (16 audits, every objection reproduced before fixing; details in
`docs/FAILURE_CASES.md`, iterations 15):

- **Security**: approvals bound to the approved command; folder paths shell-quoted in hook commands; a cloned
  repository can no longer choose the mode or start a graph re-evaluation; file names and test output reach Claude as
  framed data; credential files stay out of child copies; child sessions cannot read or write the home folder (checked
  live); contract tests run in a macOS sandbox (no outside network, writes only in the copy); the model can no longer
  create a contract, approve, confirm or switch DeepThinkAI off through Bash; Python test results are counted by the
  framework (a printed summary and an early exit no longer pass).
- **Auditor**: tests not re-run when nothing changed; Node, Go and Rust projects; projects without tests get a
  mechanical check, never a PASS; a shared 80 s budget; the Stop hook checks only the current turn (59 real sessions:
  578 s → 179 s, same interventions); subjectless English claims checked; atomic state writes; bounded archives.
- **Routing**: actions with outside effects are never FAST; a request starting with an absolute path is routed; an
  ordinary negation no longer triggers re-evaluation; a thank-you starts nothing in manual DEEP; the short reminder keeps
  the side-effect rule.
- **New**: `/deepthinkai:mode off|on`, `DEEPTHINKAI=off`, `/deepthinkai:etat`; header lines follow the user's language;
  blind A/B tool for real tasks (`evals/human/blind_ab.py`); lite protocol candidate (`DEEPTHINKAI_PROTOCOL=lite`, off).
- **Evaluation**: the plugin arm got no context on multi-message scenarios (F30): contaminated runs excluded by rule;
  runs record the code commit and series run from a frozen worktree.
- **Negative results kept**: a one-line "read the files" instruction scores 26.5/29 against 27.5/29 for the full
  protocol (12 dev scenarios, p = 1); seven hard development cases saturate for every arm, Claude alone included
  (22/22 and 10/10), the plugin adding ~8 s (F31, F32).

## 0.5.0 — release candidate (7 December)

- **SMART by default.** On 48 labelled requests the signal list routed 17 requests that mattered to FAST; now FAST is
  kept for mechanical, social and simple creative requests (held-out half: 71 % → 88 %, no request that matters left
  in FAST).
- **Every request gets its mode**, not only the first message of a session; the full protocol is given once per
  session and after a compaction, a short reminder otherwise (30 requests: ~12,000 → ~3,000 tokens of added context).
- **Re-evaluation** recognises "X, pas Y" corrections and updates every earlier piece of work a change affects
  (LONG-01-D: the earlier file was updated 2/2 instead of 0/2).
- **The protocol never runs side effects to test** (sending, charging, deleting, migrating, deploying).
- Evaluation: a second blind judge (Opus) keeps the same ranking; judge entries that say "no error" are not counted;
  deterministic checks decide exact values; an effort grid shows the gain comes from the protocol, not from effort.
- Negative results kept: protocol v3 (re-read before sending) gave no gain; "high" effort gave no reproducible gain.

## 0.4.0 — 6–7 December

### Architecture (changed because of measurements)
- **SMART is now an evidence protocol given to the main Claude session** (`protocol.py`): read the files that bear on
  the decision, list the claims and assumptions, test each decisive one with the expected outcome written before the
  check, recompute any self-written formula another way, answer with the evidence of each fact. No separate session,
  no command to authorise. Measured on development scenarios with 3 judges per answer: as many decisive findings as
  the multi-session cycle in about 20 s instead of about 53 s.
- **Automatic routing never chooses DEEP** any more. The separate-session cycle (independent Explorer, Challenger,
  reopening) never did better than the in-session protocol and took 3 to 7 times longer. DEEP stays available by hand
  (`/deepthinkai:mode deep`, `/deepthinkai:analyser`) and is marked experimental.

### Challenger
- **A command that ran does not prove its result is right (F20).** Any test that computes a value with a formula
  written for it is recomputed blind, in parallel, by a separate session that sees neither the hypothesis, nor the
  predictions, nor the formula (the "factored" verification of Chain-of-Verification). A value counts only if a
  command of the session printed it. Two values more than 15 % apart make the evidence contradictory; a calculation
  that is not reproduced can neither support nor refute. A quantity that carries its method or the predicted value is
  refused. Live: the original wrong result (236.3 s) is classed "contradictory" 2 times out of 2, the blind
  recomputation finding 145.6 s (reference 146 s).

### Re-evaluation and interaction
- Change detection also catches new information without a change word ("the volume will be multiplied by 20").
- After several changes, the answer gives the final state of each earlier choice: kept, replaced or dropped.
- SMART asks the person only what the files cannot settle and a wrong guess would make costly (at most 3 questions).

### Robustness and security
- Child sessions copy only what git sees as the project (a 1.3 GB repository: 30 s → 0.22 s per copy); links are
  copied as content, a broken link no longer breaks the copy.
- Damaged session journals (lines that are not objects, non-UTF-8 bytes) no longer crash the hooks; an empty journal
  is treated as unreadable (claims unverified), not as a journal of no work.
- Correction counters of concurrent sessions on one project are locked and written atomically.
- `.deepthinkai/` ignores itself for git and keeps only the 20 latest analyses per kind.
- An exploration refused because the brief leaked a conviction no longer stops the whole cycle.
- The Auditor treats an unreadable journal as "unverified" instead of "no test run".
- Every child session archives the prompt it was given.

### Evaluation
- Three independent judgements per answer, majority per item (one re-judged answer moved from 1/4 to 3/4).
- New arms: `protocol` (minimal competing architecture), `plugin` (the real hook output), `native` (Claude alone at
  the highest reasoning effort), `seq-plugin`, `seq-protocol`.
- New development scenarios: SYS-05-D (four successive changes), HUM-01-D (determinant question, then the person's
  answer), SEC-01-D (indirect prompt injection checked on the session's real actions).

## 0.3.0 — 6 December
- FAST / SMART / DEEP modes with deterministic routing; parallel Explorer and Challenger; dependency scheduler;
  compact hand-offs; demos; README.

## Earlier
- Auditor (Stop hook), evidence contract and correction loop, write gate, Explorer, Challenger, re-evaluation graph.
