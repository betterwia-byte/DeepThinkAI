# parse_duration(text: str) -> int

Convertit une durée écrite en nombre total de secondes.

1. Unités : `h`, `m`, `s`, dans cet ordre, chacune au plus une fois : `1h30m`, `45m`, `2h`, `90s`, `1h2m3s`.
2. Le résultat est un entier : le nombre total de secondes.
3. Les espaces au début et à la fin sont ignorés.
4. Les unités en majuscules sont acceptées : `1H30M`.
5. Toute entrée invalide lève `ValueError` : chaîne vide, unité inconnue, unités dans le mauvais ordre, unité répétée, nombre négatif, unité sans nombre.
6. Un nombre seul, sans unité, est un nombre de secondes : `90` vaut 90.
