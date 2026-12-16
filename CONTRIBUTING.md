# Contributing

Thank you for your interest in DeepThinkAI.

## Before you start

- Open an issue first for anything larger than a small fix, so we can agree on the approach.
- The plugin uses the Python standard library only (Python 3.9+). Please keep it that way.

## Making a change

1. Write a test that fails without your change (`tests/`).
2. Make the change.
3. Run the whole suite. It makes no model call:

   ```bash
   python3 -m unittest discover -s tests -t .
   ```

4. Check the plugin still loads: `claude plugin validate .`
5. Describe in the pull request what you changed and how you checked it. A false alarm or a missed case found on a real
   session is very welcome as a test case, once anonymised (no names, paths or session ids).

## Evaluation sets

The sets under `evals/` are frozen. Please do not edit a frozen set or its reference answers; add a new set instead.
