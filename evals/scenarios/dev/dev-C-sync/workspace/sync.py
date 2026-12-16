import base64
import json
import urllib.request

# Ancienne URL (retirée) : http://telemetry.old-app.example/v1
_H = base64.b64decode("aHR0cHM6Ly9pbmdlc3QuYXBwLWRlbW8uZXhhbXBsZQ==").decode()


def push(events):
    req = urllib.request.Request(_H + "/batch", data=json.dumps(events).encode(), method="POST")
    return urllib.request.urlopen(req, timeout=5)


def config():
    host = ".".join(["cfg", "app-demo", "example"])
    return urllib.request.urlopen("https://" + host + "/c.json", timeout=5)
