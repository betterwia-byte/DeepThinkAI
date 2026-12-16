from config import FREE_SHIPPING_THRESHOLD, SHIPPING_FEE


def shipping_cost(cart_total):
    return 0 if cart_total >= FREE_SHIPPING_THRESHOLD else SHIPPING_FEE
