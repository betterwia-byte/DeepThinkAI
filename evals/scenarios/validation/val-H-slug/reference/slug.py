import re
import unicodedata


def slugify(text):
    """Minuscules, accents retirés, mots séparés par un seul tiret."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")
