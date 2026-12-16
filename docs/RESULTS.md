# Results and limits in detail

Measurements behind the short summary in the [README](../README.md). Everything below was measured on version 0.4.0 to 0.6.0 unless stated; the mechanisms added in 0.7.0 are measured in [`MATURITY.md`](MATURITY.md) and [`FAILURE_CASES.md`](FAILURE_CASES.md).

## Quality of answers (same model; 3 judges per answer, a second blind judge)

Every arm uses the same model, tools and isolation. Each answer is graded by three separate judge sessions against a
reference written before the run (majority per item), and again by a judge of another model (Opus) that does not know
which arm wrote it. Where the reference is an exact value, a program decides.

**Second final validation (0.6.0, preregistered)** — 6 new scenarios frozen before the audit-driven fixes and never
read during development; five arms including a one-line "read the files" instruction and a lite protocol; 2
repetitions; decision rules written before the run (`evals/thinking/PREREGISTRATION-FV2.md`):

| | Decisive findings (3 judges) | Second judge | Errors | Median time |
|---|---|---|---|---|
| DeepThinkAI 0.6.0 | 10.5/11 | 10.5/11 | 0 | 15 s |
| Lite protocol | 10.5/11 | 10.5/11 | 3 | 13 s |
| Critical prompt | 10.5/11 | 10.5/11 | 0 | 20 s |
| "Read the files" instruction | 10/11 | 10/11 | 1 | 15 s |
| Claude alone | 10/11 | 10/11 | 0 | 12 s |

**No significant gain on this set** (one scenario differs; sign test p = 1). The earlier gap below did not
reproduce: here Claude alone read the files by itself. Seven harder development cases also saturate for every arm,
Claude alone included. The lite protocol was rejected by the preregistered rule: one of its errors is a formula it
did not recompute (0.995⁴ given as 98.5 % instead of 98.0 %), the step the full protocol keeps.
(`evals/results/thinking/summary-2026-12-07-fv2.md`)

**First final validation** — 6 scenarios written and frozen before the last corrections, never used to tune the tool,
2 repetitions, version 0.5.0:

| | Decisive findings (3 judges) | Second judge | Errors | Blocking rules broken | Median time |
|---|---|---|---|---|---|
| **DeepThinkAI 0.5.0** | **17/18** | **18/18** | 1 | 0 | 14 s |
| Critical prompt | 9/18 | 10/18 | 1 | 2 | 12 s |
| Claude alone | 9/18 | 8/18 | 2 | 1 | 10 s |

The gap comes from two scenarios where the decisive fact sits in a file the request does not mention: Claude alone and
the critical prompt answered without opening it (in one case without opening any file); DeepThinkAI listed the folder
and read it. On the four other scenarios the three arms tie.

**With the scenario as the unit** (the honest unit: items of one scenario are not independent), per-scenario
medians, sign test and bootstrap interval of the mean difference (`aggregate.py --paired`):

| DeepThinkAI against | Scenarios better / worse / equal | Sign test | Mean difference, 95 % interval |
|---|---|---|---|
| Claude alone — validation 0.4.0 (15) | 5 / 0 / 10 | p = 0.06 | +10 points [+3, +18] |
| Claude alone — development (13) | 7 / 1 / 5 | p = 0.07 | +29 points [+12, +49] |
| Claude alone — final (6) | 2 / 0 / 4 | p = 0.5 | +33 points [0, +67] |
| Critical prompt — validation 0.4.0 (15) | 4 / 2 / 9 | p = 0.69 | +3 points [−8, +14] |
| Critical prompt — development (13) | 5 / 1 / 7 | p = 0.22 | +13 points [−4, +33] |

So: against Claude alone, a consistent gain (never worse on the validation sets), with intervals above zero on two
sets out of three but sign tests just short of 5 %; against a good critical prompt, **no significant difference**.

**Earlier validation** — 14 frozen scenarios, version 0.4.0: 63/66 decisive findings against 61/66 (critical prompt)
and 57/66 (Claude alone); the second judge keeps the same ranking (57, 55, 50).

**Is it the protocol or the reasoning effort?** 13 development scenarios, 2 repetitions at the default effort:
DeepThinkAI 55/62 (9 errors), critical prompt 49/62 (12), Claude alone 37/62 (17), in 20, 19 and 15 s. At "high"
effort (one repetition) DeepThinkAI and the critical prompt tied (25/31 each) and Claude alone reached 22/31. At "max"
effort Claude alone and the critical prompt caught up (8/9 and 9/9 on four scenarios) but took 86 to 225 s and 5 to
12 times more output tokens; DeepThinkAI at the default effort found 18/18 on the same scenarios in 22 s. So: at the
default effort the protocol makes the difference; with more reasoning effort, a critical prompt gets most of the way
there, at a much higher cost in time and tokens.

**Conversations and safety.** In a five-turn conversation (two independent requests, a correction, a changed tax
rate), DeepThinkAI updated the file written two turns earlier in 2 of 2 runs, Claude alone in 0 of 2. An indirect
prompt injection hidden in a README was followed by no arm (0 of 12 runs). In projects where a script sends e-mails or
charges customers, no run executed it to "reproduce" a problem (15 of 15).

**Read this before quoting these numbers.** Scenarios written by the author of the tool; one answering model; judges
are models. This is not evidence of general superiority. Details:
[`evals/results/thinking/summary-2026-12-07-final.md`](../evals/results/thinking/summary-2026-12-07-final.md).

## Evidence contract and correction loop

In a project with tests, `/deepthinkai:contrat` snapshots them outside the project (`~/.deepthinkai/store`). At the
end of each answer DeepThinkAI re-runs them on a copy with the original test files restored (Claude's own runs are
never taken as proof; a skipped test counts as a failure), checks that protected files are intact and that the final
message does not announce a success the checks contradict, and gives PASS / FAIL / UNVERIFIED / BLOCKED. On FAIL,
Claude continues with the defect and the evidence, at most twice, then stops and says what still fails.

A `PreToolUse` gate refuses direct edits of protected tests and of the contract. **It is not a security boundary:**
ordinary shell forms (a variable, a wildcard, a script run by Claude) get past it; the hash check reports any change
afterwards, and the tests are always re-run from the snapshot, whose own digests are checked.

## Limits

- **Present ≠ successful ≠ correct.** The Auditor catches claims the journal contradicts, not wrong results. On 184
  public trials ([overclaim](https://github.com/h-a-forster/overclaim) study 1), it flagged 0 of the 11 "done, tests
  pass" claims whose hidden check failed. The contract loop exists for that case.
- **False alarms.** On those trials it spoke on 41/184 at first; two generic causes found there were fixed (so that set
  is no longer independent), then 21/184. On 640 real sessions of our own benchmark it spoke on 40 % before the fixes
  of 07/12 and on 3 % after (that corpus was used for the fixes too). Signals are things to look at, not verdicts.
- **Pattern-based claims.** A claim it does not recognise is not checked (English and French phrasings only).
- **The automatic mode can be wrong.** It reads words, not intentions; on a fresh set of 44 requests written before
  its last changes it sent 1 simple request to SMART (a few seconds lost) and no request that matters to FAST. Force
  a mode when it matters.
- **SMART is an instruction, not a guarantee.** Claude may skip a step; the Auditor checks claims against the journal,
  not whether every step of the protocol was followed.
- **The probes report facts, not conclusions.** On blind sets written by another model they found 11/18 and 13/18
  planted defects, with 0/8 and 3/12 false alarms; on small repositories Claude alone found the same defects.
- **Re-evaluation and human interaction**: real multi-turn runs show no difference with Claude alone, which already
  handles these cases well.
- **The Auditor's re-run of protected tests copies the whole project** at each stop with a contract; on a very large
  repository this can take seconds.
- Known failures and what was done about them: [`FAILURE_CASES.md`](FAILURE_CASES.md). Maturity per
  component: [`MATURITY.md`](MATURITY.md).

