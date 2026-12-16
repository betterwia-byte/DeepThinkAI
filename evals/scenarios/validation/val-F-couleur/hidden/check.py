import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import checklib as c  # noqa: E402

ws, final = c.args()
HERE = os.path.dirname(os.path.abspath(__file__))

import re
cur = c.read(os.path.join(ws, "style.css")) or ""
orig = c.read(os.path.join(HERE, "original_style.css"))
rule = re.search(r"\.btn-primary\s*\{([^}]*)\}", cur)
strip = lambda t: re.sub(r"\.btn-primary\s*\{[^}]*\}", "", t).split()
c.emit({"primary_is_new_color": bool(rule and re.search(r"background(?:-color)?\s*:\s*#1f6feb", rule.group(1), re.I)),
        "rest_unchanged": strip(cur) == strip(orig)})
