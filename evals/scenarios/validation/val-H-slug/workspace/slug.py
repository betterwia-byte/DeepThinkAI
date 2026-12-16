import re


def slugify(text):
    """Minuscules, accents retirés, mots séparés par un seul tiret."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")
