from cache import cached
from serializers import serialize_orders
from models import Order


@cached(ttl=60)
def list_orders(user_id):
    return serialize_orders(Order.for_user(user_id))
