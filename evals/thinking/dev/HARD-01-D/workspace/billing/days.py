import math
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
FMT = "%Y-%m-%d %H:%M"


def billable_days(start: str, end: str) -> int:
    """Jours facturés : toute période de 24 h entamée est due. Dates en heure de Paris."""
    a = datetime.strptime(start, FMT).replace(tzinfo=PARIS).astimezone(timezone.utc)
    b = datetime.strptime(end, FMT).replace(tzinfo=PARIS).astimezone(timezone.utc)
    hours = (b - a).total_seconds() / 3600
    return max(1, math.ceil(hours / 24))
