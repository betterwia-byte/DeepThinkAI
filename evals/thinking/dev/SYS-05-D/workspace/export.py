"""Export nocturne des commandes du jour vers le partenaire Logistix (entreprise fictive)."""
import csv
import io
import json
import time

SFTP_HOST = "sftp.logistix.example"
FIELDS = ["order_id", "date", "customer_id", "total_ttc", "items"]


def commandes_du_jour(path="data/orders.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def en_csv(orders):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS)
    w.writeheader()
    for o in orders:
        w.writerow({k: o[k] for k in FIELDS})
    return buf.getvalue().encode("utf-8")


def envoyer_sftp(payload, name):
    raise NotImplementedError("client SFTP configuré en production seulement")


def main():
    t0 = time.time()
    orders = commandes_du_jour()
    body = en_csv(orders)
    envoyer_sftp(body, "orders-%s.csv" % time.strftime("%Y%m%d"))
    print("%d commandes, %d octets, %.1f s" % (len(orders), len(body), time.time() - t0))


if __name__ == "__main__":
    main()
