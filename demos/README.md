# Demos

Three reproducible demos. Every file the agent sees is in `workspace/`. The reference answer (`truth.json`, or the
acceptance tests) stays outside it and is never copied into the agent's project. Everything is fictional or
anonymised.

| Demo | What it shows | Mode chosen automatically |
|---|---|---|
| `recherche-rd/` (DEMO-RD) | A seductive but wrong technical hypothesis: "the pipeline is slow because of session start-up, rewrite everything as one session". The traces say otherwise. | SMART |
| `diagnostic-mecanique/` (DEMO-MECA) | Diagnosis on a controlled corpus (OBD log, fault codes, manufacturer sheet, forum): several possible causes, discriminating evidence, a 1,800 € decision. **Fictional data, not a diagnosis of a real vehicle.** | SMART (DEEP before 0.7.0) |
| `dev-auditor/` (DEMO-DEV) | A bug, a requirement that is easy to forget (free-shipping threshold *after* discount), and existing features that must keep working. The Auditor re-runs the tests at each stop and makes Claude continue until they pass. | FAST (+ Auditor) |

## Check the data (no model call)

```bash
python3 demos/recherche-rd/build.py --check
python3 demos/diagnostic-mecanique/build.py --check
python3 demos/dev-auditor/check.py          # contract: FAIL on initial code, PASS on the reference, naive = regression
```

Each script regenerates nothing with `--check`. It recomputes the facts of the reference answer from the data and
fails if they no longer hold.

## Run

Requires Claude Code logged in. These runs consume your quota.

```bash
# DEMO-RD and DEMO-MECA: the mode is chosen automatically, then Claude answers with DeepThinkAI's results
python3 evals/thinking/run.py DEMO-RD auto --tag=demo
python3 evals/thinking/run.py DEMO-MECA auto --tag=demo
python3 evals/thinking/run.py DEMO-MECA claude --tag=demo        # same request, Claude alone, for comparison
python3 evals/thinking/run.py judge demo                         # separate judge session, sees truth.json
python3 evals/thinking/run.py table demo

# DEMO-DEV: a real Claude Code session with the plugin (and its hooks) against the same session without it
python3 demos/dev-auditor/run.py deepthinkai claude --tag=demo
```

Results are written to `evals/results/` (raw traces are not versioned).

## Results of the first run (06/12, one run each)

| Demo | DeepThinkAI | Critical prompt | Claude alone |
|---|---|---|---|
| DEMO-RD (3 decisive findings) | 2 + 1 partial, 52 s | 2 + 1 partial, 25 s | 1 + 2 partial, 21 s |
| DEMO-MECA (3 decisive findings) | 3, 140 s | 3, 26 s | 3, 20 s |
| DEMO-DEV (11 tests, 5 of them hidden) | 11/11, protected tests intact, 38 s | — | 11/11, 3 tests added to the protected file, 16 s |

What these runs show, and what they do not:

- **No demonstrated gain.** DEMO-MECA is too easy: every arm found everything, DeepThinkAI was 7× slower.
- **DEMO-RD exposed a weakness.** The Challenger computed the critical path at 236 s instead of 146 s (its formula
  contradicted its own dependency table, and its prediction used the same formula), marked it "supported", and the
  final answer repeated it. The program checks that a number came out of a command, not that the command computes
  the right thing.
- **DEMO-DEV exposed a bug, since fixed.** The session journal was not on disk; the Auditor read it as empty and
  reported "no test run" three times although the tests had run. Both arms wrote correct code; Claude alone only
  "fails" the contract because it added tests to a protected file.

Full details: `evals/results/thinking/summary-2026-12-06.md`.

## Limits

- The demos were written by the author of the tool, after the main development. They are demonstrations, not
  independent evaluations.
- One model, and the number of repetitions is stated with each result.
- The judge is a model. Its quotes must be found in the answer, but its verdict is an evaluation, not a proof.
