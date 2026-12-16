from datetime import date

DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def add_months(d: date, months: int) -> date:
    m = d.month + months
    year = d.year + m // 12
    month = m % 12 or 12
    day = min(d.day, DAYS[month - 1])
    return date(year, month, day)
