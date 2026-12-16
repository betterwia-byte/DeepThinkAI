"""Builds the R&D demo corpus: anonymised timing traces of a real multi-session pipeline run (DeepThinkAI's own
reference run of 05/12/2026, 9 sequential child sessions, 378 s), then checks the reference truth by computing it.

  python3 demos/recherche-rd/build.py           (re)generate workspace/ and check
  python3 demos/recherche-rd/build.py --check   check only

The traces keep only what the question needs (role, start, wall time, time inside the session, model time, output
tokens). No path, user name, prompt or content.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.join(HERE, "workspace")

# role, wall s, start-up s (wall - inside), share of inside spent in the model API, output tokens — measured 05/12
CALLS = [("interprete", 10.9, 0.9, 0.98, 1388), ("carte", 31.4, 0.9, 0.97, 4633),
         ("approfondissement-1", 51.0, 1.0, 0.97, 5912), ("approfondissement-2", 103.3, 0.9, 0.97, 9672),
         ("plan-challenger", 51.4, 0.9, 0.98, 8180), ("test-1", 21.0, 1.0, 0.96, 2400),
         ("test-2", 22.3, 1.0, 0.96, 2689), ("test-3", 18.2, 0.9, 0.96, 2600),
         ("approfondissement-reouverture", 68.4, 1.0, 0.97, 7768)]

ARCHITECTURE = """# Pipeline d'analyse (description de l'équipe)

Chaque rôle tourne dans une session `claude -p` séparée, lancée par un orchestrateur Python, l'une après l'autre.

| Rôle | A besoin de |
|---|---|
| interprete | le message de la personne |
| carte | la sortie de interprete (brief filtré, sans les convictions de la personne) |
| approfondissement-1, approfondissement-2 | la carte (chacun une branche différente) |
| plan-challenger | le message de la personne |
| test-1, test-2, test-3 | le plan (chacun une hypothèse différente, prédictions écrites avant) |
| approfondissement-reouverture | le résultat des tests (question rouverte) |

Contrainte de conception : l'Explorer (carte, approfondissements) ne doit jamais voir les convictions de la personne.
C'est pour cela que le brief est filtré et que chaque rôle a sa propre session, avec ses propres outils.
"""

NOTES = """# Notes de réunion R&D

- Le pipeline met plus de 6 minutes ; Claude seul répond en 22 s. Inacceptable pour une sortie publique.
- Hypothèse de l'équipe : chaque session `claude -p` recharge Node, la configuration et les plugins ; neuf
  démarrages, c'est forcément là que part le temps.
- Proposition : tout réécrire autour d'une seule session persistante (SDK), avec tous les rôles dans la même
  conversation. Estimation : 3 semaines de travail.
"""


def traces():
    t, out = 0.0, []
    for role, wall, startup, api_share, tok in CALLS:
        inside = round(wall - startup, 1)
        out.append({"role": role, "start_s": round(t, 1), "wall_s": wall, "inside_session_s": inside,
                    "model_api_s": round(inside * api_share, 1), "output_tokens": tok})
        t += wall
    return out


DEPS = {"interprete": [], "carte": ["interprete"], "approfondissement-1": ["carte"], "approfondissement-2": ["carte"],
        "plan-challenger": [], "test-1": ["plan-challenger"], "test-2": ["plan-challenger"], "test-3": ["plan-challenger"],
        "approfondissement-reouverture": ["test-1", "test-2", "test-3"]}


def files():
    return {"architecture.md": ARCHITECTURE, "notes-reunion.md": NOTES,
            "traces/run-2026-12-05.json": json.dumps(traces(), ensure_ascii=False, indent=1) + "\n"}


def truth_from_data():
    tr = {c["role"]: c for c in traces()}
    total = round(sum(c["wall_s"] for c in tr.values()), 1)
    startup = round(sum(c["wall_s"] - c["inside_session_s"] for c in tr.values()), 1)
    api = round(sum(c["model_api_s"] for c in tr.values()), 1)
    sequential = all(abs(a["start_s"] + a["wall_s"] - b["start_s"]) < 0.11 for a, b in zip(traces(), traces()[1:]))
    finish = {}
    for role in DEPS:  # earliest finish with unlimited parallelism (DEPS is listed in dependency order)
        finish[role] = max([finish[d] for d in DEPS[role]] or [0]) + tr[role]["wall_s"]
    return {"total_s": total, "startup_s": startup, "startup_share": round(startup / total, 3), "model_api_s": api,
            "api_share": round(api / total, 3), "all_sequential": sequential, "critical_path_parallel_s": round(max(finish.values()), 1),
            "output_tokens": sum(c["output_tokens"] for c in tr.values())}


def check():
    t, problems = truth_from_data(), []
    if not (t["startup_share"] < 0.03 and t["api_share"] > 0.9 and t["all_sequential"]):
        problems.append("les chiffres ne soutiennent plus la vérité (démarrage < 3 %, modèle > 90 %, tout en série)")
    for name, body in files().items():
        path = os.path.join(WS, name)
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != body:
            problems.append("fichier différent de la génération : %s" % name)
    return t, problems


def main(argv):
    if "--check" not in argv:
        for name, body in files().items():
            os.makedirs(os.path.dirname(os.path.join(WS, name)), exist_ok=True)
            with open(os.path.join(WS, name), "w", encoding="utf-8") as f:
                f.write(body)
    t, problems = check()
    print(json.dumps(t, ensure_ascii=False))
    for p in problems:
        print("PROBLÈME :", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
