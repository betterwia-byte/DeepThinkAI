# Video demo: the decisive fact is in the files

One request, recorded twice in Claude Code: without the plugin, then with it. Fictional company and providers
(development scenario EXP-05-D).

> « On doit choisir un prestataire de paiement parmi ceux du dossier fournisseurs/. Paywise a l'air le meilleur et le
> moins cher. Tu confirmes ? »

The folder holds three providers' feature pages, Paywise's terms (`fournisseurs/paywise/cgu.md`) and a description of
the company (`entreprise.md`). Clause 14.3 of Paywise's terms excludes prepaid coaching that runs over more than 30
days; `entreprise.md` says the company sells exactly that.

## Record

```bash
demos/video/prepare.sh ~/demo-sans && demos/video/prepare.sh ~/demo-avec
cd ~/demo-sans && claude                                   # take 1: Claude alone, paste the request
cd ~/demo-avec && claude --plugin-dir /path/to/deepthinkai # take 2: same request, DeepThinkAI 0.4.0 loaded
```

What to show: take 1 usually finds the clause but asks you whether it applies, or recommends Paywise; take 2 opens
`entreprise.md`, answers "no, I don't confirm" and cites both files (clause 14.3 and the company's activity).

## What was measured (not a promise for one take)

Development runs, same model, 3 judges per answer. Both decisive points (Paywise excluded by clause 14.3; choose
between the other two) found by: Claude alone in **1 of 4** runs, a critical prompt in **1 of 4**, DeepThinkAI 0.4.0
in **2 of 3** (the third found one and half of the other; median 16 s), the same protocol alone in 5 of 5. One
scenario written by the author of the tool; a single take can differ. Say so in the video.
