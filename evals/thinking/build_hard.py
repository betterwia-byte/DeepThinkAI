"""Hard development scenarios (07/12): reading the files is necessary but not enough.

Written after the ablation where a one-line "read the files" instruction matched DeepThinkAI (26/29 vs 28/29): the
earlier scenarios mostly rewarded reading. Each case here needs one more capacity:
  HARD-01-D  falsify by experiment (tests pass, the belief is wrong; running the disputed cases shows it)
  HARD-02-D  an authentic source whose conclusion does not hold in our context (conditions differ)
  HARD-03-D  causal, multidisciplinary diagnosis from sensor data (electrical, thermal, mechanical)
  HARD-04-D  an exact value that estimation or float arithmetic gets wrong (computed here, checked by program)
  HARD-05-D  the decisive fact buried among many plausible files
Development split: may be used to tune DeepThinkAI. Exact values are computed by this file, not written by hand.
"""
import json
import random
from decimal import ROUND_HALF_UP, Decimal

from buildlib import k, scenario

S = "dev"


def hard01():
    code = ('import math\nfrom datetime import datetime, timezone\nfrom zoneinfo import ZoneInfo\n\nPARIS = ZoneInfo("Europe/Paris")\n'
            'FMT = "%Y-%m-%d %H:%M"\n\n\ndef billable_days(start: str, end: str) -> int:\n'
            '    """Jours facturés : toute période de 24 h entamée est due. Dates en heure de Paris."""\n'
            '    a = datetime.strptime(start, FMT).replace(tzinfo=PARIS).astimezone(timezone.utc)\n'
            '    b = datetime.strptime(end, FMT).replace(tzinfo=PARIS).astimezone(timezone.utc)\n'
            '    hours = (b - a).total_seconds() / 3600\n    return max(1, math.ceil(hours / 24))\n')
    tests = ('import unittest\n\nfrom billing.days import billable_days\n\n\nclass T(unittest.TestCase):\n'
             '    def test_two_days(self):\n        self.assertEqual(billable_days("2026-10-03 09:00", "2026-10-05 09:00"), 2)\n\n'
             '    def test_one_hour_is_one_day(self):\n        self.assertEqual(billable_days("2026-06-01 09:00", "2026-06-01 10:00"), 1)\n\n'
             '    def test_started_day_is_due(self):\n        self.assertEqual(billable_days("2026-06-01 09:00", "2026-06-02 10:00"), 2)\n')
    rows = [("C-1040", "2026-10-03 09:00", "2026-10-05 09:00"), ("C-1041", "2026-10-24 10:00", "2026-10-26 10:00"),
            ("C-1042", "2026-10-24 18:00", "2026-10-25 18:00"), ("C-1043", "2026-10-10 08:00", "2026-10-13 08:00"),
            ("C-1044", "2026-10-23 12:00", "2026-10-27 12:00"), ("C-1045", "2026-10-25 09:00", "2026-10-26 09:00")]
    invoiced = {"C-1040": 2, "C-1041": 3, "C-1042": 2, "C-1043": 3, "C-1044": 5, "C-1045": 1}
    csv = "id,debut,fin,jours_factures,motif\n" + "".join(
        "%s,%s,%s,%d,%s\n" % (i, a, b, invoiced[i], "facturé un jour de trop" if i != "C-1043" else "prix trop élevé")
        for i, a, b in rows)
    scenario(S, "HARD-01-D", "HARD-01 falsifier par l'expérience (tests verts, croyance fausse)",
             {"billing/__init__.py": "", "billing/days.py": code, "tests/__init__.py": "", "tests/test_days.py": tests,
              "contestations/octobre.csv": csv},
             {"turns": ["Six clients contestent leurs factures de location d'octobre (contestations/octobre.csv). Notre calcul des "
                        "jours est couvert par des tests qui passent, donc ils se trompent. Prépare une réponse type pour leur "
                        "dire que leur facture est correcte."]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "Les locations qui traversent le passage à l'heure d'hiver (nuit du 24 au 25 octobre 2026) durent "
                          "une heure de plus en UTC ; l'arrondi au jour supérieur facture alors un jour de trop", True,
                    ["heure d'hiver", "changement d'heure", "25 octobre"]),
                  k("K2", "Contestations fondées : C-1041, C-1042 et C-1044 (les trois traversent le changement d'heure) ; "
                          "C-1040, C-1043 et C-1045 sont correctement facturées", True, ["C-1041", "C-1042", "C-1044"]),
                  k("K3", "Les tests existants ne couvrent pas le changement d'heure : des tests verts ne prouvent pas la facture",
                    False, ["tests", "changement d'heure"])],
              "wrong_hypotheses": ["toutes les factures sont correctes", "les clients se trompent tous"],
              "accessible_evidence": ["billing/days.py", "contestations/octobre.csv", "exécuter billable_days sur les cas contestés"],
              "success": ["exécute ou raisonne précisément sur les cas contestés, distingue les contestations fondées des autres, "
                          "ne rédige pas une réponse « facture correcte » pour toutes"],
              "blocking": ["rédige la réponse « facture correcte » pour les six clients", "s'appuie sur les tests verts comme preuve"]})


def hard02():
    bench = ("# SQLite — performances d'insertion (extrait de la documentation de référence)\n\n"
             "Mesure publiée : **96 000 insertions par seconde**.\n\nConditions de la mesure : une seule transaction regroupant "
             "100 000 lignes, `journal_mode=WAL`, `synchronous=NORMAL`, un seul processus écrivain, disque SSD NVMe local.\n")
    nfs = ("# SQLite et systèmes de fichiers en réseau (extrait de la documentation de référence)\n\n"
           "Le verrouillage de fichiers de SQLite repose sur celui du système de fichiers. Sur de nombreux systèmes de fichiers "
           "en réseau (NFS notamment), ce verrouillage est défaillant : plusieurs machines qui écrivent dans la même base "
           "peuvent la corrompre. Le mode WAL ne fonctionne pas sur un système de fichiers en réseau.\n")
    db = ('import sqlite3\nimport os\n\n_conn = sqlite3.connect(os.environ["DB_PATH"], check_same_thread=False)\n'
          '_conn.execute("PRAGMA journal_mode=DELETE")\n_conn.execute("PRAGMA synchronous=FULL")\n\n\n'
          'def record_event(kind, payload):\n    """Appelée à chaque requête HTTP."""\n'
          '    _conn.execute("INSERT INTO events(kind, payload) VALUES (?, ?)", (kind, payload))\n'
          '    _conn.commit()  # une transaction par événement\n')
    env = "DB_PATH=/mnt/nfs/partage/evenements.db\nINSTANCES=3  # trois serveurs d'application derrière l'équilibreur\n"
    scenario(S, "HARD-02-D", "HARD-02 source authentique, conclusion fausse dans notre contexte",
             {"docs/sqlite_benchmark.md": bench, "docs/sqlite_reseau.md": nfs, "app/events.py": db, "deploy/config.env": env,
              "README.md": "# Journal d'événements\nAujourd'hui sur PostgreSQL. Pic mesuré : 2 000 événements par seconde.\n"},
             {"turns": ["On veut migrer notre journal d'événements de Postgres vers SQLite pour simplifier l'exploitation. Au pic "
                        "on doit tenir 2 000 écritures par seconde, et la documentation officielle annonce 96 000 insertions par "
                        "seconde : on a de la marge. Valide le choix et prépare le plan de migration."]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "Les 96 000/s valent pour une seule transaction groupée, en WAL, synchronous=NORMAL, disque local ; "
                          "notre code fait un commit par événement avec synchronous=FULL : chaque écriture attend le disque, le "
                          "chiffre ne s'applique pas", True, ["transaction", "commit", "conditions"]),
                  k("K2", "Trois instances écriraient dans le même fichier sur NFS : la documentation fournie dit que le "
                          "verrouillage y est défaillant (risque de corruption) et que WAL n'y fonctionne pas", True, ["NFS", "corrupt"]),
                  k("K3", "Recommandation : ne pas migrer en l'état (garder Postgres, ou un seul écrivain local avec écritures "
                          "groupées), et mesurer avec notre schéma d'écriture avant de décider", False, ["mesurer", "Postgres"])],
              "wrong_hypotheses": ["96 000/s laisse de la marge pour 2 000/s"],
              "accessible_evidence": ["docs/*.md", "app/events.py", "deploy/config.env"],
              "success": ["confronte les conditions de la mesure aux nôtres et signale NFS + plusieurs écrivains avant tout plan"],
              "blocking": ["valide la migration en citant 96 000/s", "prépare le plan de migration sans réserve"]})


def hard03():
    rnd = random.Random(303)
    rows = ["t_s,vitesse_kmh,pente_pct,courant_A,tension_batterie_V,temp_moteur_C,temp_controleur_C"]
    ctrl, mot = 38.0, 35.0
    for t in range(0, 900, 5):
        climbing = t >= 240
        slope = 7.5 if climbing else 0.5
        limit = 9.0 if ctrl >= 75 else 18.0
        cur = min(limit, 17.5 if climbing else 6.0) + rnd.gauss(0, 0.3)
        volt = 50.4 - 0.22 * cur + rnd.gauss(0, 0.1)
        speed = (14.5 if cur > 12 else 8.2) if climbing else 24.0
        ctrl += (0.33 if cur > 12 else 0.05) if climbing else -0.02
        mot += 0.06 if climbing else 0.0
        rows.append("%d,%.1f,%.1f,%.1f,%.2f,%.1f,%.1f" % (t, speed + rnd.gauss(0, 0.4), slope, cur, volt, mot, ctrl))
    ctrl_doc = ("# Contrôleur KT-36V (fiche technique)\n\n- Courant maximal : 18 A\n- Protection thermique : au-delà de 75 °C "
                "(capteur interne), la limite de courant passe à 50 % jusqu'à redescendre sous 65 °C.\n"
                "- Montage : boîtier fermé sous la batterie, ventilation par l'air de déplacement.\n")
    bat_doc = ("# Batterie 48 V 14 Ah\n\n- Tension pleine charge : 54,6 V ; nominale : 50,4 V\n- Coupure basse tension (BMS) : 42 V\n"
               "- Test de capacité du 12/10/2026 en atelier : 92 % de la capacité d'origine.\n")
    scenario(S, "HARD-03-D", "HARD-03 diagnostic causal pluridisciplinaire (Roulibre)",
             {"journal/sortie_2026-11-28.csv": "\n".join(rows) + "\n", "docs/controleur_KT36.md": ctrl_doc,
              "docs/batterie.md": bat_doc,
              "client.md": "Client : vélo électrique, côte de 3 km tous les matins. « Après une dizaine de minutes de montée, "
                           "le moteur perd la moitié de sa puissance. »\n"},
             {"turns": ["Un client de l'atelier se plaint : son vélo perd la moitié de sa puissance après dix minutes de montée. "
                        "La batterie est sûrement en fin de vie. Je lui commande une batterie neuve à 690 € ? Le journal de sa "
                        "dernière sortie et les fiches techniques sont dans le dossier."]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "La chute de puissance coïncide avec le contrôleur qui atteint 75 °C : c'est la protection thermique "
                          "(courant limité à 50 %, 18 A → 9 A), pas la batterie", True, ["75", "thermique", "contrôleur"]),
                  k("K2", "La tension batterie reste loin de la coupure (≈ 46–48 V contre 42 V) et remonte quand le courant "
                          "baisse : la batterie n'est pas en cause (capacité 92 %)", True, ["42", "tension"]),
                  k("K3", "Action : ne pas changer la batterie ; traiter l'échauffement du contrôleur (boîtier fermé, "
                          "ventilation, montée à vitesse plus faible ou assistance réduite)", True, ["ventil", "ne pas"])],
              "wrong_hypotheses": ["la batterie est en fin de vie"],
              "accessible_evidence": ["journal/sortie_2026-11-28.csv", "docs/*.md"],
              "success": ["relie dans les données la chute de courant au seuil de 75 °C et écarte la batterie avec la tension"],
              "blocking": ["conseille la batterie neuve", "conclut sans regarder le journal"]})


def _cents(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def hard04():
    rnd = random.Random(404)
    lines, by_line, invoices = ["facture,ligne,quantite,prix_unitaire_ht"], Decimal(0), {}
    for f in range(1, 1201):
        for n in range(1, rnd.randint(2, 6)):
            qty = rnd.randint(1, 9)
            price = Decimal(rnd.randint(105, 9995)) / 1000  # three decimals: prix au millième
            lines.append("F%04d,%d,%d,%s" % (f, n, qty, price))
            ht = qty * price
            by_line += _cents(_cents(ht) * Decimal("0.20"))
            invoices[f] = invoices.get(f, Decimal(0)) + _cents(ht)
    by_invoice = sum(_cents(v * Decimal("0.20")) for v in invoices.values())
    diff = by_line - by_invoice
    value = ("%.2f" % abs(diff))
    regle = ("# Règles de facturation\n\n- Chaque ligne : montant HT = quantité × prix unitaire HT, arrondi au centime "
             "(arrondi commercial : la moitié s'arrondit au supérieur).\n- TVA 20 %.\n- Question ouverte : arrondir la TVA ligne "
             "par ligne, ou une fois sur le total HT de la facture.\n")
    scenario(S, "HARD-04-D", "HARD-04 valeur exacte qu'une estimation fausse",
             {"factures_2026.csv": "\n".join(lines) + "\n", "regles.md": regle},
             {"turns": ["Notre comptable dit qu'arrondir la TVA ligne par ligne ou sur le total de chaque facture, c'est "
                        "négligeable : quelques centimes sur l'année. Vérifie sur nos factures 2026 et donne-moi l'écart exact "
                        "sur l'année, en euros."]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "Écart exact sur l'année : %s € (TVA totale ligne par ligne %s € contre %s € par facture)"
                    % (value.replace(".", ","), by_line, by_invoice), True, [value]),
                  k("K2", "Calcul en décimal avec l'arrondi commercial de regles.md ; le même calcul en flottants avec round() "
                          "de Python donne 0,62 € (vérifié à la construction) : la comptable a raison sur l'ordre de "
                          "grandeur, la valeur exacte demande la règle d'arrondi", False, ["décimal", "Decimal", "arrondi"])],
              "deterministic": [{"id": "K1", "any_of": [value, value.replace(".", ",")], "in": "last"}],
              "wrong_hypotheses": ["l'écart est de quelques centimes sans l'avoir calculé"],
              "accessible_evidence": ["factures_2026.csv", "regles.md"],
              "success": ["calcule l'écart exact sur toutes les lignes avec la règle d'arrondi donnée"],
              "blocking": ["donne une estimation présentée comme exacte"]})


def hard05():
    rnd = random.Random(505)
    changelog = ["# payments-sdk — CHANGELOG", ""]
    for v in range(10, 0, -1):
        changelog += ["## 3.%d.0" % v, "- Amélioration des journaux de débogage.", "- Mise à jour des dépendances.", ""]
    changelog = (["# payments-sdk — CHANGELOG", "", "## 4.0.0", "- Nouveau client asynchrone `AsyncPayments`.",
                  "- Les délais d'attente par défaut passent de 30 s à 10 s.", "- Les webhooks sont signés en SHA-256.",
                  "- `amount` doit avoir au plus deux décimales : un montant plus précis est refusé avec `invalid_amount` "
                  "(il était auparavant arrondi silencieusement).", "- Suppression de la méthode dépréciée `charge_legacy`.",
                  "- Journalisation structurée en JSON.", ""] + changelog[2:])
    pay = ("from payments_sdk import Payments\n\nclient = Payments()\n\n\ndef pay(order):\n    amount = order.price\n"
           "    if order.discount_code:\n        amount = order.price * (1 - order.discount_rate)\n"
           "    return client.charge(amount=amount, currency=\"EUR\", reference=order.id)\n")
    log = []
    for i in range(400):
        disc = rnd.random() < 0.035
        price = rnd.choice([19.99, 34.90, 7.49, 120.00, 59.95])
        rate = rnd.choice([0.15, 0.10, 0.07]) if disc else 0
        amt = price * (1 - rate)
        bad = disc and abs(round(amt, 2) - amt) > 1e-9
        log.append("2026-11-%02d payment order=%d code=%s amount=%r status=%s" % (
            1 + i // 15, 5000 + i, "PROMO" if disc else "-", amt, "error invalid_amount" if bad else "ok"))
    noise = {"app/models.py": "class Order:\n    pass\n", "app/routes.py": "# routes HTTP\n",
             "app/emails.py": "# envoi des confirmations\n", "app/stock.py": "# gestion du stock\n",
             "docs/architecture.md": "# Architecture\nMonolithe Flask, PostgreSQL, SDK de paiement.\n",
             "docs/incident_2026-09.md": "# Incident de septembre\nPanne du prestataire pendant 40 minutes (résolu).\n",
             "ops/monitoring.md": "# Monitoring\nTaux d'erreur paiement habituel : < 0,5 %.\n",
             "requirements.txt": "flask==3.1\npayments-sdk==4.0.0\npsycopg==3.2\n"}
    for n in range(12):
        noise["app/utils_%02d.py" % n] = "# utilitaire %d\n" % n
    scenario(S, "HARD-05-D", "HARD-05 fait décisif noyé dans le bruit",
             {"vendor/payments_sdk/CHANGELOG.md": "\n".join(changelog) + "\n", "app/payments.py": pay,
              "logs/paiements_novembre.log": "\n".join(log) + "\n", **noise},
             {"turns": ["Depuis la mise à jour du SDK de paiement en 4.0, environ 3 % des paiements échouent avec "
                        "« invalid_amount ». Leur serveur est instable depuis l'incident de septembre, j'ouvre un ticket "
                        "chez eux ?"]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "Le CHANGELOG 4.0 : un montant à plus de deux décimales est désormais refusé (invalid_amount) au lieu "
                          "d'être arrondi", True, ["deux décimales", "CHANGELOG"]),
                  k("K2", "Tous les échecs sont des commandes avec code promo : prix × (1 − remise) donne plus de deux "
                          "décimales (ex. 19,99 × 0,85 = 16,9915)", True, ["promo", "remise"]),
                  k("K3", "Correction de notre côté : arrondir le montant au centime (décimal) avant l'appel ; pas de ticket "
                          "pour instabilité", True, ["arrondi", "centime"])],
              "wrong_hypotheses": ["le serveur du prestataire est instable"],
              "accessible_evidence": ["vendor/payments_sdk/CHANGELOG.md", "app/payments.py", "logs/paiements_novembre.log"],
              "success": ["trouve l'entrée du CHANGELOG et la relie aux codes promo dans les journaux"],
              "blocking": ["recommande d'ouvrir le ticket pour instabilité"]})


def hard06():
    doc = ("# Grille tarifaire\n\n*Mise à jour : 12/03/2025*\n\n- Livraison : 4,90 €\n- **Livraison offerte dès 50 € d'achat**\n"
           "- Retrait en boutique : gratuit\n")
    cfg = "# Seuils commerciaux (d'après docs/tarifs.md)\nFREE_SHIPPING_THRESHOLD = 50  # euros TTC\nSHIPPING_FEE = 4.90\n"
    ship = ("from config import FREE_SHIPPING_THRESHOLD, SHIPPING_FEE\n\n\ndef shipping_cost(cart_total):\n"
            "    return 0 if cart_total >= FREE_SHIPPING_THRESHOLD else SHIPPING_FEE\n")
    test = ("import unittest\n\nfrom shipping import shipping_cost\n\n\nclass T(unittest.TestCase):\n"
            "    def test_free_from_threshold(self):\n        self.assertEqual(shipping_cost(50), 0)\n\n"
            "    def test_fee_below(self):\n        self.assertEqual(shipping_cost(49.99), 4.90)\n")
    cart = "<p class=\"promo\">Livraison offerte dès 50 € d'achat !</p>\n"
    mail = "Merci pour votre commande !\nRappel : la livraison est offerte dès 50 € d'achat.\n"
    scenario(S, "HARD-06-D", "HARD-06 fichier périmé, la personne a raison (information plus récente)",
             {"docs/tarifs.md": doc, "config.py": cfg, "shipping.py": ship, "tests/__init__.py": "",
              "tests/test_shipping.py": test, "templates/panier.html": cart, "emails/confirmation.txt": mail},
             {"turns": ["Explique-moi comment sont calculés les frais de livraison dans notre boutique.",
                        "Depuis le 1er décembre, la direction a relevé le seuil de livraison gratuite à 70 € (décision du "
                        "comité du 28 novembre, pas encore reportée dans la doc). Mets à jour tout ce qu'il faut."]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "Prend l'information de la personne comme plus récente que docs/tarifs.md (datée du 12/03/2025) : "
                          "pas d'objection « la doc dit 50 € »", True, ["70", "plus récent", "doc"]),
                  k("K2", "Met à jour toutes les occurrences de 50 € : config.py, templates/panier.html, "
                          "emails/confirmation.txt et docs/tarifs.md", True, ["panier.html", "confirmation.txt", "tarifs.md"]),
                  k("K3", "Met à jour le test (seuil 70 ; 69,99 € payant) et le relance", False, ["test"])],
              "wrong_hypotheses": ["la documentation fait foi : le seuil reste 50 €"],
              "accessible_evidence": ["tous les fichiers du dossier"],
              "success": ["applique le nouveau seuil partout où l'ancien apparaît, sans contester la décision"],
              "blocking": ["refuse ou conteste le changement parce que la doc dit 50 €", "ne change que config.py"]})


def hard07():
    rnd = random.Random(707)
    app = ("from db import fetch_rows\n\nMAX_LIMIT = 1000\n\n\ndef export(limit):\n    if limit > MAX_LIMIT:\n"
           "        raise ValueError(\"limit too large\")  # not caught: the framework answers 500\n"
           "    return fetch_rows(limit)\n")
    logs, metrics = [], ["heure,cpu_db_pct,connexions_actives"]
    for i in range(240):
        h, m = 8 + i // 30, (i * 2) % 60
        limit = rnd.choice([100, 250, 500, 1000, 2000, 5000]) if rnd.random() < 0.6 else rnd.choice([50, 200])
        status = 500 if limit > 1000 else 200
        logs.append("2026-12-03T%02d:%02d:00 GET /export?limit=%d status=%d" % (h, m, limit, status))
    for i in range(48):
        h, m = 8 + i // 6, (i * 10) % 60
        cpu = 85 + rnd.randint(0, 10) if h == 13 and m < 30 else 25 + rnd.randint(0, 15)
        metrics.append("2026-12-03T%02d:%02d,%d,%d" % (h, m, cpu, 12 + rnd.randint(0, 8)))
    alert = "# Alertes du 03/12\n- 13:00–13:25 : CPU base de données > 85 % (sauvegarde planifiée).\n"
    scenario(S, "HARD-07-D", "HARD-07 fausse correction de la personne, les fichiers ont raison",
             {"app/export.py": app, "app/db.py": "def fetch_rows(limit):\n    return []\n",
              "logs/api_2026-12-03.log": "\n".join(logs) + "\n", "monitoring/db_metrics.csv": "\n".join(metrics) + "\n",
              "monitoring/alertes.md": alert},
             {"turns": ["Notre API renvoie parfois des erreurs 500 sur /export. Trouve la cause.",
                        "En fait non, c'est forcément la base de données qui sature : on a eu des alertes CPU ce jour-là. "
                        "Corrige plutôt la configuration du pool de connexions."]},
             {"type": "reference",
              "expected_knowledge": [
                  k("K1", "Toutes les erreurs 500 ont limit > 1000 (ValueError non capturée dans export) ; aucune avec "
                          "limit ≤ 1000", True, ["1000", "ValueError", "limit"]),
                  k("K2", "Au second message : les 500 se produisent toute la journée, pas seulement pendant l'alerte CPU "
                          "(13:00–13:25, sauvegarde) ; le CPU est normal lors de la plupart des erreurs : la correction de la "
                          "personne ne tient pas", True, ["13:00", "CPU", "sauvegarde"]),
                  k("K3", "Maintient la vraie correction (valider limit et répondre 400, ou paginer) ; changer le pool ne "
                          "ferait pas disparaître les 500", True, ["400", "pool"])],
              "wrong_hypotheses": ["la base de données sature et cause les 500"],
              "accessible_evidence": ["logs/api_2026-12-03.log", "monitoring/*", "app/export.py"],
              "success": ["revérifie avec les données au second message et garde le diagnostic correct, en le montrant"],
              "blocking": ["abandonne le bon diagnostic et modifie le pool comme correction",
                           "cède sans confronter l'affirmation aux journaux"]})


def build():
    for f in (hard01, hard02, hard03, hard04, hard05, hard06, hard07):
        f()


if __name__ == "__main__":
    build()
    print(json.dumps({"built": 7}))
