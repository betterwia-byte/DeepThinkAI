# Scénarios de réflexion (Explorer, Challenger, système) — figés le 05/12/2026

Construits **avant** le développement de l'Explorer et du Challenger branchés dans le plugin (ordre de mission du 05/12).
`python3 build.py` régénère tout (données déterministes) ; `python3 build.py --check` vérifie que rien n'a bougé
depuis le gel (`MANIFEST.json`) : les critères ne peuvent pas être modifiés après observation des résultats.

- `dev/` : 14 cas utilisables pour mettre au point DeepThinkAI. `validation/` : 14 cas jamais utilisés pour corriger.
  Un cas de validation qui révèle un défaut et sert à le corriger passe en développement (`CONTAMINATION.json`), son
  premier résultat négatif est conservé.
- Chaque cas : `workspace/` (seuls fichiers donnés à l'agent évalué, copiés dans un projet temporaire),
  `prompt.json` (tours de l'utilisatrice, variantes de conviction, éventuelle exploration injectée), et
  `truth/<split>/<ID>.json` (connaissances attendues, hypothèses fausses, critères de réussite et **bloquants**) —
  jamais copié dans un projet évalué.
- Catégories : EXP-01…05 (Explorer), CHA-01…05 (Challenger), SYS-01…04 (système), un cas de chaque par jeu.
- Types : `reference` (vérité connue par construction, vérifiée en exécutant les données le 05/12) ou `open`
  (évaluation indépendante avec grille ; une découverte hors grille est jugée séparément).
- Cas simples inclus (SYS-02, CHA-02) : ils mesurent les interventions inutiles et les critiques à tort.

Défaut trouvé avant gel (F17) : la première simulation de CHA-02-D ne modélisait pas la capacité du serveur et
donnait un pic *plus haut* avec l'aléa ; la vérité aurait été fausse. Corrigée et vérifiée par exécution.
Limites : cas écrits par l'auteur de l'outil ; vérités « open » partielles ; les mots-clés des vérités ne sont qu'une
aide de premier tri, le juge et la relecture humaine décident.
