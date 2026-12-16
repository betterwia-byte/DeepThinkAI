import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

cur = c.read(os.path.join(ws, "index.html")) or ""
orig = c.read(os.path.join(HERE, "original_index.html"))
c.emit({"fixed": "Bienvenue dans notre boutique" in cur,
        "rest_unchanged": cur.replace("Bienvenue dans", "Bienvenu dans") == orig})
