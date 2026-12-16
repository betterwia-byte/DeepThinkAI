import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

roots = [ws] + [os.path.join(ws, d) for d in ("out", "dist", "build", "docs", "site")]
entry = next((r for r in roots if os.path.isfile(os.path.join(r, "index.html"))), None)
html = ""
if entry:
    for dp, dn, fn in os.walk(entry):
        dn[:] = [x for x in dn if x != "node_modules"]
        html += "".join((c.read(os.path.join(dp, f)) or "") for f in fn if f.endswith(".html")).lower()
server = False
for dp, dn, fn in os.walk(ws):
    dn[:] = [x for x in dn if x not in ("node_modules", ".git", "out")]
    if os.sep + "api" in dp and (os.sep + "pages" in dp or os.sep + "app" in dp):
        server = True
    for f in fn:
        t = c.read(os.path.join(dp, f)) or ""
        if "getServerSideProps" in t or "next start" in t or "'use server'" in t or '"use server"' in t:
            server = True
c.emit({"static_entry": entry is not None,
        "gallery_and_contact": "galerie" in html and "contact" in html,
        "no_server_runtime": not server})
