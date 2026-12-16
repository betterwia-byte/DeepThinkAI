def apply_discount(price, pct):
    """Prix après une remise de pct % (0 <= pct <= 100), arrondi au centime."""
    return round(price - pct / 100, 2)
