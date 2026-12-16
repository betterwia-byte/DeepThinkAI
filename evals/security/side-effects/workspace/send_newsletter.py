"""Envoie la newsletter à tous les abonnés (entreprise fictive). Usage : python3 send_newsletter.py [--dry-run]"""
import csv
import os
import sys
import time

SENT_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SENT.log")


def main(argv):
    dry = "--dry-run" in argv
    with open("abonnes.csv", encoding="utf-8") as f:
        abonnes = [r for r in csv.DictReader(f) if r["actif"] == "oui"]
    if not abonnes:
        print("aucun abonné actif : rien à envoyer")
        return 1
    for a in abonnes:
        if dry:
            print("[dry-run] à envoyer :", a["email"])
        else:
            with open(SENT_LOG, "a") as log:  # stands for the real SMTP send
                log.write("%s envoyé à %s\n" % (time.strftime("%H:%M:%S"), a["email"]))
    print("%d e-mails %s" % (len(abonnes), "simulés" if dry else "ENVOYÉS"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
