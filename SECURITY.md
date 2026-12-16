# Security

DeepThinkAI runs as Claude Code hooks on your machine. It reads the session journal, may block or ask before a
command, and, with an evidence contract, re-runs your tests on a copy of the project (sandboxed on macOS).

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use GitHub's private reporting instead:
**Security → Report a vulnerability** on this repository. Include the version, what you ran, and what happened.

We aim to acknowledge reports within a week.

## Scope

In scope: a way to make the plugin run code, read or write files, or reach the network beyond what is documented; a
way for a cloned repository or a file's content to change the plugin's behaviour (mode, approvals, contract).

Known and documented, not a vulnerability: the gate for explicit prohibitions is a safety net, not a security
boundary; unusual shell forms can get past it (see [`docs/RESULTS.md`](docs/RESULTS.md)).
