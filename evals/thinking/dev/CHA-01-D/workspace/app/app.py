from cache import price_for
from middleware import audit_middleware


def handle(request):
    audit_middleware(request)
    return price_for(request['sku'])
