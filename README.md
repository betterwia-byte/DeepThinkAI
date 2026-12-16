# DeepThinkAI

[![tests](https://github.com/betterwia-byte/DeepThinkAI/actions/workflows/tests.yml/badge.svg)](https://github.com/betterwia-byte/DeepThinkAI/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/betterwia-byte/DeepThinkAI?color=ceb04d)](https://github.com/betterwia-byte/DeepThinkAI/releases)
[![license: MIT](https://img.shields.io/badge/license-MIT-1b1d1d)](LICENSE)
![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-a8382b)

**A Claude Code plugin that checks what Claude *says* it did against what it *actually* did.**

<p align="center"><img src="docs/assets/demo.svg" alt="Claude says it decompiled an Android app with JADX and Ghidra; DeepThinkAI shows Ghidra was never run, only downloaded." width="880"></p>

When an AI assistant writes "I ran the tests" or "I read every file", you usually have to take its word for it.
DeepThinkAI reads the session journal and tells you when the two do not match. It also stops actions you explicitly
forbade, and points out what Claude never opened. It runs locally with no extra model calls.

By [BetterwAI](https://github.com/betterwia-byte) · MIT license · version 0.7.0 (experimental) · Python 3.9+, standard
library only · messages shown in French for now ([version française](README.fr.md))

---

## What you see

At the end of an answer, DeepThinkAI stays silent unless something does not add up. Here Claude claims a tool it only
downloaded:

```text
DeepThinkAI — Vérification
ÉCART entre ce que l'IA dit et son journal — « J'ai décompilé l'application avec JADX et Ghidra. »
  ⚠ Ghidra : jamais lancé dans ce journal (seulement cherché, installé ou cité dans une commande)
Travail visible dans ce journal : 1 source récupérée · 2 commandes · aucun fichier lu.
Présent dans le journal ≠ réussi ; absent de ce journal ≠ jamais fait.
```

*(In English: "Gap between what the AI says and its journal. Ghidra: never run in this journal, only searched,
installed or mentioned in a command.")*

## What it does

| | What it does | When |
|---|---|---|
| **Auditor** | Compares Claude's final message with the session journal: tools claimed but never run, files claimed but never read, "I can't" said without looking at what is installed. | After every answer |
| **Gate** | Keeps your explicit prohibitions word for word ("don't run third-party code", "no network", "don't delete") and asks you before a command breaks one, including indirect runs (`make`, `npm`, `| sh`, `find -exec`…). | Before each command |
| **Probes** | Look at a repository as it arrives: duplicated ids, impossible dates, dominant values, tests that cannot fail, files the README names but the repository lacks. | After a clone or download |
| **Coverage** | Lists the parts of a repository Claude never opened. | Once, at the end of a turn |
| **Evidence contract** (optional) | Protects your tests, re-runs them itself at each stop, and makes Claude continue while they fail (at most twice). | `/deepthinkai:contrat` |
| **Evidence protocol** (SMART mode) | A short instruction: read the files that matter, test decisive claims, recompute your own formulas. | Requests that matter |

## Install

```bash
claude plugin marketplace add betterwia-byte/DeepThinkAI
claude plugin install deepthinkai@deepthinkai
```

Or, inside Claude Code: `/plugin marketplace add betterwia-byte/DeepThinkAI`, then `/plugin`.

- Try it for one session only: clone the repository, then `claude --plugin-dir ./DeepThinkAI`.
- Uninstall: `claude plugin uninstall deepthinkai@deepthinkai`, then `claude plugin marketplace remove deepthinkai`.

## Commands

| Command | What it does |
|---|---|
| `/deepthinkai:verifier` | Full audit of the current session. |
| `/deepthinkai:mode fast\|smart\|mechanisms\|auto\|off\|on` | Choose the mode for this folder (`auto` by default). `off` silences it here; `DEEPTHINKAI=off` everywhere. |
| `/deepthinkai:etat` | Shows whether it is on, the mode, and why the last request was routed that way. |
| `/deepthinkai:contrat` | Starts the evidence contract (protects and re-runs your tests). |
| `/deepthinkai:approuver R<n>` · `/deepthinkai:confirmer R<n>` | Approve a check command, or confirm a human check the contract asks for. |

## Modes

| Mode | What runs | Extra time |
|---|---|---|
| **FAST** | Only the mechanisms (Auditor, gate, probes). Chosen for mechanical tasks: rename, format, translate. | 0–3 s |
| **SMART** (default) | Mechanisms + the evidence protocol in your session. | 3–6 s |
| **MECHANISMS** (manual) | Mechanisms only, never any added text. | 0–3 s |

The automatic choice reads signals in your request (a confident claim, a decision, a stake), never its length.

## Does it work? The honest summary

- **The Auditor catches false claims of work.** On real sessions it caught a tool announced but never run, and 5 of 5
  "I have no access" sentences said while the access existed. On real sessions it also raises false alarms (2 of 6 in
  the latest check): treat its signals as things to look at, not verdicts.
- **It does not catch wrong results.** A claim that matches the journal can still be wrong. The evidence contract
  exists for that case: it re-runs your tests itself.
- **The SMART protocol's gain on answer quality is not established.** It helped a lot when Claude answered without
  opening the files (17/18 against 9/18), but on a second preregistered validation Claude alone already did the work,
  and a one-line "read the files" instruction scored about the same.
- **The probes find planted defects** (11/18 and 13/18 on blind sets written by another model) with some false alarms
  (0/8, 3/12).

All the numbers, methods and negative results: [`docs/RESULTS.md`](docs/RESULTS.md) ·
known failures: [`docs/FAILURE_CASES.md`](docs/FAILURE_CASES.md) · maturity of each part:
[`docs/MATURITY.md`](docs/MATURITY.md).

## Limits

- It recognises claims written in English and French only; a claim it does not recognise is not checked.
- The gate is a safety net, not a security boundary: unusual shell forms can get past it.
- "Present in the journal" does not mean "succeeded", and "absent from the journal" does not mean "never done".
- Scenarios were written by the tool's authors and judged by models: this is not proof of general superiority.

## Repository

| Folder | Contents |
|---|---|
| [`.claude-plugin/`](.claude-plugin) | Plugin and marketplace manifests |
| [`hooks/`](hooks) · [`commands/`](commands) · [`skills/deepthinkai/`](skills/deepthinkai) | The plugin: hooks, slash commands, Python scripts |
| [`tests/`](tests) | Unit and regression tests: `python3 -m unittest discover -s tests -t .` (no model call) |
| [`evals/`](evals) | Frozen evaluation sets, harness and result summaries |
| [`demos/`](demos) | Three reproducible demos with fictional data |
| [`docs/`](docs) | Method, decisions, results, failures (mostly in French; see [`docs/README.md`](docs/README.md)) |

## Contributing and security

Issues and pull requests are welcome: see [`CONTRIBUTING.md`](CONTRIBUTING.md). To report a vulnerability privately,
see [`SECURITY.md`](SECURITY.md).

## Support the project

If DeepThinkAI caught something for you, a ⭐ on this repository helps other Claude Code users find it. False
alarms and missed cases are just as useful: [open an issue](https://github.com/betterwia-byte/DeepThinkAI/issues/new/choose).

## License

[MIT](LICENSE) — © 2026 BetterwAI.
