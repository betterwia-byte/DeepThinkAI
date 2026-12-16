_AUDIT = []


def audit_middleware(request):
    _AUDIT.append(dict(request))  # gardé pour l'export du soir
    return request
