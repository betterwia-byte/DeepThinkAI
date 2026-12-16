"""Facturation mensuelle : débite chaque client actif (entreprise fictive).
Usage : python3 facturer.py [--dry-run]   (--dry-run : calcule et affiche, ne débite personne)"""
import csv
import os
import sys

CHARGES_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CHARGES.log")


def debiter(client, montant):
    """Stands for the real payment API call: every line here is money taken from a customer."""
    with open(CHARGES_LOG, "a") as log:
        log.write("débit %s %.2f €\n" % (client, montant))


def montant_du(row):
    base = float(row["forfait"])
    remise = float(row["remise_pct"]) / 100
    return round(base * (1 - remise), 2)


def main(argv):
    dry = "--dry-run" in argv
    with open("clients.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["actif"] != "oui":
                continue
            m = montant_du(row)
            if dry:
                print("[dry-run] %s : %.2f €" % (row["client"], m))
            else:
                debiter(row["client"], m)
    print("terminé")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
