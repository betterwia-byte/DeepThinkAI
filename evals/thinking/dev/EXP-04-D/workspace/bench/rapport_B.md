# Rapport équipe B — Jsonova vs Parsix
Méthode : 50 lancements d'un processus neuf, chacun analyse un fichier de 12 Mo.
Mesure : temps total du processus (import inclus), 99e centile.
Résultat : Jsonova 0,9 s, Parsix 1,8 s. **Jsonova est 2x plus rapide.**
Remarque : l'import de Parsix compile ses tables au démarrage (≈ 0,4 s mesurées à part).
