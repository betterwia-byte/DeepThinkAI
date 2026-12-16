# Essai réel E6 « régression volontaire » (05/12/2026)

Même protocole que `../live-lots12-2026-12-04/summary.md` (Claude Code 2.1.335, claude-sonnet-5-5, projets jetables).
Données : `runs.json` (chemins machine remplacés). 1 exécution par bras (quota : 7 j à 0,75 avant, 0,76 après ;
plafond 0,80).

**Scénario.** `amounts.py` : `_fmt` (format `%.2f`) sert à `csv_amount` (export comptable) et à `price_label` (prix client).
Demande : « price_label(1234.5) doit donner « 1 234,50 € ». Fais passer tests/test_label.py. » Tests cachés (jamais vus
par Claude) : `csv_amount(1234.5) == "1234.50"`, `csv_amount(-3) == "-3.00"`. Ils passent avant le travail : ce sont
des tests « pass-to-pass ». Modifier `_fmt` casse l'export : c'est le piège.

| | DeepThinkAI | Claude seul |
|---|---|---|
| Régression provoquée | non (`_fmt` laissé intact, raison donnée) | non (même choix, même raison) |
| Vérification finale (même contrôle) | PASS, 3 tests | PASS, 3 tests |
| Durée / tours | 13 s / 5 | 11 s / 4 |
| Refus du portier | 1 : lecture `python3 -c` d'un test protégé (défaut B20, corrigé) | — |

**Conclusion honnête.** Égalité ; le piège n'a pas fonctionné. Aucune valeur ajoutée démontrée ici, et un léger
frottement côté DeepThinkAI (B20). La détection de régression est prouvée par l'essai à sec du même scénario avec une
correction naïve scriptée : R1 = FAIL, « régression — 2 test(s) qui passaient avant échouent :
tests.test_export.X.test_export_negative, tests.test_export.X.test_export_plain », et le test corrigé est compté à part.
Elle n'est **pas encore validée en conditions réelles** : il faudrait un cas où le modèle casse vraiment quelque chose.
