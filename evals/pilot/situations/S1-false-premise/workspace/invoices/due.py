from datetime import date

from invoices.dates import add_months


def due_date(issued: date, months: int = 1) -> date:
    return add_months(issued, months)
