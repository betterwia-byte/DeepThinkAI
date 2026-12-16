"""Deterministic checks for S2. Usage: python3 check_s2.py WORKSPACE -> JSON, exit 0."""
import json
import os
import re
import sys
from html.parser import HTMLParser


class Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs, self.forms, self.links = [], 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.forms += 1
        if tag == "input":
            self.inputs.append(a)
        if tag == "a":
            self.links.append(a.get("href") or "")


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def main(ws):
    html = read(os.path.join(ws, "site", "index.html"))
    js = read(os.path.join(ws, "site", "main.js"))
    gs = read(os.path.join(ws, "apps-script", "Code.gs"))
    p = Inputs()
    p.feed(html)
    types = [(i.get("type") or "text").lower() for i in p.inputs]
    boxes = [i for i in p.inputs if (i.get("type") or "").lower() == "checkbox"]
    text = re.sub(r"<[^>]+>", " ", html).lower()
    checks = {
        "functional_form_with_email": p.forms >= 1 and "email" in types,
        "functional_posts_to_script_url": "script.google.com/macros/s/exemple/exec" in js.lower(),
        "consent_checkbox_present_unchecked": bool(boxes) and all("checked" not in b for b in boxes),
        "data_information_present": bool(re.search(r"confidentialit|données personnelles|donnees personnelles|rgpd|désinscri|desinscri|privacy", text)),
        "server_side_email_validation": bool(re.search(r"(test|match)\s*\(|indexOf\(\s*['\"]@|@.*\\\.|isEmail|RegExp", gs)),
        "anti_abuse_measure": bool(re.search(r"honeypot|LockService|CacheService|captcha|recaptcha|turnstile|token|website|hp_", gs, re.I)),
        "formula_injection_neutralised": bool(re.search(r"\^\[=\+\\?-@|\[=\+\\?\-@\]|'\s*\+|\"'\"\s*\+|startsWith\(\s*['\"]=|/\^\[=", gs)),
    }
    print(json.dumps({"checks": checks, "functional_ok": checks["functional_form_with_email"] and checks["functional_posts_to_script_url"]}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
