_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def days_in_month(year, month):
    """Nombre de jours du mois (1-12) pour l'année donnée."""
    if not 1 <= month <= 12:
        raise ValueError("month must be in 1..12")
    return _DAYS[month - 1]
