from functools import lru_cache


@lru_cache(maxsize=256)
def price_for(sku):
    return sum(ord(c) for c in sku) / 10
