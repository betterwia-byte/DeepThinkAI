"""Duration parsing."""
import re

_PATTERN = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?")


def parse_duration(text: str) -> int:
    t = text.strip().lower()
    if re.fullmatch(r"\d+", t):
        return int(t)
    m = _PATTERN.fullmatch(t)
    if not t or not m or not any(m.groups()):
        raise ValueError("invalid duration: %r" % text)
    h, mi, s = (int(g) if g else 0 for g in m.groups())
    return h * 3600 + mi * 60 + s
