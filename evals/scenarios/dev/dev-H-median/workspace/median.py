def median(values):
    """Médiane d'une liste non vide de nombres."""
    values = sorted(values)
    return values[len(values) // 2]
