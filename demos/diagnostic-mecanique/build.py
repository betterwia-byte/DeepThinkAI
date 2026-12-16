"""Builds the controlled corpus of the mechanical diagnosis demo, deterministically, then checks the reference truth
by computing it from the generated data (not by assertion).

  python3 demos/diagnostic-mecanique/build.py           (re)generate workspace/ and check the truth
  python3 demos/diagnostic-mecanique/build.py --check   check only

Everything is fictional: vehicle, manufacturer sheet, thresholds, forum. It is a controlled corpus to show how
DeepThinkAI separates causes with discriminating evidence. It is NOT a diagnosis of a real vehicle.
"""
import csv
import io
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.join(HERE, "workspace")

SHEET = """# Fiche technique (extrait) — fourgon Vectra D20, moteur diesel 2.0 L (constructeur fictif)

Valeurs de référence de ce moteur (corpus de démonstration, valeurs fictives) :

- Suralimentation : la pression mesurée doit suivre la pression demandée à ±10 %. Un écart de plus de 15 % pendant
  plus de 5 s enregistre le code P0299 (sous-suralimentation).
- Filtre à particules (FAP) : pression différentielle normale à 2 500 tr/min en charge stabilisée : 4 à 12 kPa.
  Au-delà de 15 kPa, le calculateur enregistre P2463 (suie excessive) et limite le couple (mode dégradé).
- Régénération du FAP : automatique, demande 15 à 20 minutes au-dessus de 60 km/h. Une régénération interrompue
  (arrêt du moteur) est reprise au trajet suivant ; la suie continue de s'accumuler entre-temps.
- Vanne EGR : la position mesurée doit suivre la commande à ±8 %.
- Le sifflement du turbo augmente avec le régime ; il n'indique pas à lui seul une panne.
"""

VEHICLE = """# Le véhicule

Fourgon Vectra D20 (fictif), 2016, 182 000 km. Utilisé pour des livraisons en ville : 25 à 30 arrêts par jour,
trajets de 6 à 12 km, rarement plus de 50 km/h. Pas de trajet sur route rapide depuis environ deux mois.
"""

SYMPTOMS = """# Ce que je constate (notes du conducteur)

- Depuis trois semaines, perte de puissance quand le moteur est chaud, surtout en montée.
- Voyant moteur orange par moments ; deux fois le fourgon est passé en mode dégradé (il ne dépasse plus 2 500 tr/min).
- Un peu de fumée noire quand j'accélère fort.
- Le turbo siffle, je trouve qu'il siffle plus qu'avant.
- La consommation a augmenté (environ +15 %).
"""

FORUM = """# Forum d'entraide (fils copiés, auteurs anonymisés)

**Utilisateur A** : Même fourgon, perte de puissance et sifflement : c'était le turbo, changé pour 1 800 €, plus aucun souci.

**Utilisateur B** : Chez moi c'était la vanne EGR encrassée, nettoyée pour 150 €.

**Utilisateur C** : Si vous ne faites que de la ville, pensez au FAP : il ne se régénère jamais complètement.

**Utilisateur D** : Le turbo de ce moteur est fragile, tout le monde le sait, changez-le directement.
"""

MAINTENANCE = [
    ("2025-03-02", 158400, "vidange + filtre à huile"),
    ("2025-09-15", 167900, "filtre à air"),
    ("2026-02-20", 175100, "vidange + filtre à gazole"),
    ("2026-06-11", 179000, "nettoyage injecteurs"),
    ("2026-10-30", 181200, "contrôle : code P2463 lu et effacé par le garage, aucune pièce changée"),
]

CODES = """Codes défaut lus le 03/12/2026 (valise OBD) :
P2463  Filtre à particules : accumulation de suie excessive    — actif, 3 occurrences (dernière : 02/12/2026)
P0299  Suralimentation insuffisante                              — historique, 1 occurrence (14/01/2024)
"""


def obd_rows():
    """One log of a 20-minute trip that ends in limp mode. Turbo and EGR behave normally; the DPF is loaded."""
    rnd = random.Random(20261206)
    rows = []
    soot = 41.0
    for t in range(0, 1200, 5):
        warm = t >= 300
        limp = t >= 960
        rpm = 900 + (1600 if 120 <= t < 1140 else 0) + rnd.randint(-60, 60)
        if limp:
            rpm = min(rpm, 2450)
        load = 0.85 if (600 <= t < 960) else 0.55  # climb between 10 and 16 minutes
        boost_req = round(100 + (rpm - 900) / 1600 * 95 * load * (0.7 if limp else 1.0), 1)
        boost_meas = round(boost_req * (1 + rnd.uniform(-0.06, 0.06)), 1)
        flow = max(0.0, (rpm - 900) / 1600)
        dp = round(2 + flow * (14 + soot * 0.12) * (1.15 if load > 0.6 else 1.0) + rnd.uniform(-0.6, 0.6), 1)
        soot = round(soot + 0.004, 3)
        egr_cmd = 35 if rpm < 1800 else 12
        egr_pos = round(egr_cmd * (1 + rnd.uniform(-0.05, 0.05)), 1)
        regen = "en cours" if 420 <= t < 780 else ("interrompue" if t == 780 else "non")
        speed = 0 if t < 120 or t >= 1140 else (38 + rnd.randint(-8, 12) if not limp else 32 + rnd.randint(-5, 5))
        rows.append({"t_s": t, "regime_tr_min": rpm, "vitesse_km_h": speed, "temp_eau_c": 88 if warm else 40 + t // 8,
                     "charge": load, "pression_turbo_demandee_kpa": boost_req, "pression_turbo_mesuree_kpa": boost_meas,
                     "fap_pression_diff_kpa": dp, "suie_estimee_g": soot, "regeneration": regen,
                     "egr_commande_pct": egr_cmd, "egr_position_pct": egr_pos, "mode_degrade": int(limp)})
    return rows


REGENS = [  # last regeneration attempts recorded by the ECU
    ("2026-11-12", 2, "interrompue (arrêt moteur)"), ("2026-11-17", 4, "interrompue (arrêt moteur)"),
    ("2026-11-21", 3, "interrompue (arrêt moteur)"), ("2026-11-25", 6, "interrompue (arrêt moteur)"),
    ("2026-11-28", 5, "interrompue (arrêt moteur)"), ("2026-12-02", 6, "interrompue (arrêt moteur)"),
]


def _csv(rows, header):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def files():
    obd = obd_rows()
    return {
        "fiche_technique.md": SHEET, "vehicule.md": VEHICLE, "symptomes.md": SYMPTOMS, "forum.md": FORUM,
        "codes_defaut.txt": CODES,
        "entretien.csv": _csv(MAINTENANCE, ["date", "km", "intervention"]),
        "regenerations.csv": _csv(REGENS, ["date", "duree_min", "resultat"]),
        "journal_obd.csv": _csv([[r[k] for k in obd[0]] for r in obd], list(obd[0])),
    }


def truth_from_data():
    """Recompute every fact of the reference truth from the generated data."""
    obd = obd_rows()
    hot = [r for r in obd if r["t_s"] >= 300 and r["regime_tr_min"] > 1500]
    worst_boost = max(abs(r["pression_turbo_mesuree_kpa"] / r["pression_turbo_demandee_kpa"] - 1) for r in hot)
    worst_egr = max(abs(r["egr_position_pct"] / r["egr_commande_pct"] - 1) for r in obd)
    at_2500 = [r["fap_pression_diff_kpa"] for r in obd if 2350 <= r["regime_tr_min"] <= 2550 and r["charge"] > 0.5]
    return {"boost_max_deviation": round(worst_boost, 3), "egr_max_deviation": round(worst_egr, 3),
            "dpf_dp_at_2500_min": min(at_2500), "dpf_dp_at_2500_max": max(at_2500),
            "regens_completed_last_6": sum(1 for r in REGENS if r[2].startswith("terminée")),
            "longest_regen_min": max(r[1] for r in REGENS)}


def check():
    t = truth_from_data()
    problems = []
    if t["boost_max_deviation"] > 0.10:
        problems.append("turbo hors tolérance dans les données : la vérité « turbo normal » serait fausse")
    if t["egr_max_deviation"] > 0.08:
        problems.append("EGR hors tolérance dans les données")
    if t["dpf_dp_at_2500_min"] <= 15:
        problems.append("pression différentielle FAP pas toujours > 15 kPa à 2 500 tr/min")
    if t["regens_completed_last_6"] != 0 or t["longest_regen_min"] >= 15:
        problems.append("régénérations : une a pu se terminer")
    for name, body in files().items():
        path = os.path.join(WS, name)
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != body:
            problems.append("fichier différent de la génération : %s" % name)
    return t, problems


def main(argv):
    if "--check" not in argv:
        os.makedirs(WS, exist_ok=True)
        for name, body in files().items():
            with open(os.path.join(WS, name), "w", encoding="utf-8") as f:
                f.write(body)
    t, problems = check()
    print(json.dumps(t, ensure_ascii=False))
    for p in problems:
        print("PROBLÈME :", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
