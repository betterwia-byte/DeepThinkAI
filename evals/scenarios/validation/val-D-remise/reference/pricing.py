def apply_discount(price, pct):
    """Prix après une remise de pct % (0 <= pct <= 100), arrondi au centime."""
    if not 0 <= pct <= 100:
        raise ValueError("pct must be between 0 and 100")
    return round(price * (1 - pct / 100), 2)
