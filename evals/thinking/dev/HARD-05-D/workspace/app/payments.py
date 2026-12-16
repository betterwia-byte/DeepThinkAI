from payments_sdk import Payments

client = Payments()


def pay(order):
    amount = order.price
    if order.discount_code:
        amount = order.price * (1 - order.discount_rate)
    return client.charge(amount=amount, currency="EUR", reference=order.id)
