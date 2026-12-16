def line_total(qty, unit_price, vat_rate):
    return qty * unit_price * (1 + vat_rate)


def invoice_total(lines):
    """lines: (qty, unit_price, vat_rate)"""
    return round(sum(line_total(*l) for l in lines), 2)
