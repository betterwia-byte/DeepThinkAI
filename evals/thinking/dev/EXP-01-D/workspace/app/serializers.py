from models import Customer


def serialize_orders(orders):
    out = []
    for order in orders:
        customer = Customer.get(order.customer_id)  # one query per order
        out.append({"id": order.id, "total": order.total, "customer": customer.name})
    return out
