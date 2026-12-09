"""Pure business calculations. Money is rounded to whole rupees at each charge."""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP


def day(value: str | date | datetime) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except ValueError:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def moment(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        result = value
    else:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return result.astimezone(timezone.utc).replace(tzinfo=None) if result.tzinfo else result


def months(value: date, count: int) -> date:
    index = value.year * 12 + value.month - 1 + count
    year, month_index = divmod(index, 12)
    month = month_index + 1
    return date(year, month, min(value.day, calendar.monthrange(year, month)[1]))


def years(value: date, count: int) -> date:
    return months(value, count * 12)


def rupees(value: Decimal | int | str | float, rounding=ROUND_HALF_UP) -> int:
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=rounding))


def ceil_tens(value: Decimal | int) -> int:
    return int((Decimal(value) / 10).to_integral_value(rounding=ROUND_CEILING) * 10)


PRIVATE = {"2W", "LMV_PRIVATE", "EV"}
TRANSPORT = {"LMV_TRANSPORT", "HGV", "BUS"}
CLASSES = PRIVATE | TRANSPORT


def road_tax(vehicle: dict, price: int, sunset: date, on: date) -> int:
    kind = vehicle["class"]
    if kind == "EV":
        rate = Decimal("0") if on < sunset else Decimal("0.05")
    elif kind == "2W":
        rate = Decimal("0.10") if price <= 50_000 else Decimal("0.12") if price <= 100_000 else Decimal("0.18")
    elif kind == "LMV_PRIVATE":
        rate = Decimal("0.13") if price <= 500_000 else Decimal("0.14") if price <= 1_000_000 else Decimal("0.17") if price <= 2_000_000 else Decimal("0.18")
    else:
        return 0
    return rupees(Decimal(price) * rate)


def cesses(vehicle: dict, price: int, on: date, re_registration: bool = False) -> dict:
    if vehicle["class"] == "EV":
        return {"diesel": 0, "luxury": 0, "green": 0}
    diesel = rupees(Decimal(price) * Decimal("0.02")) if vehicle["class"] == "LMV_PRIVATE" and vehicle["fuel"] == "DIESEL" else 0
    luxury = rupees(Decimal(price) * Decimal("0.01")) if price > 2_000_000 else 0
    old = on >= years(day(vehicle["first_registration_date"]), 15)
    green = (1_000 if vehicle["class"] == "2W" else 5_000) if re_registration and vehicle["class"] in PRIVATE and old else 0
    return {"diesel": diesel, "luxury": luxury, "green": green}


def quarterly_tax(vehicle: dict) -> int:
    kind = vehicle["class"]
    if kind == "LMV_TRANSPORT":
        annual = Decimal("1500") * vehicle["seats"]
    elif kind == "HGV":
        annual = Decimal("1000") * Decimal(str(vehicle["laden_tonnes"]))
    elif kind == "BUS":
        annual = Decimal("2500") * vehicle["seats"]
    else:
        return 0
    return ceil_tens(annual / 4)


def quarter_start(on: date) -> date:
    return date(on.year, ((on.month - 1) // 3) * 3 + 1, 1)


def quarter_after(on: date) -> date:
    return months(quarter_start(on), 3)


def part_months(start: date, end: date) -> int:
    if end <= start:
        return 0
    full = (end.year - start.year) * 12 + end.month - start.month
    anchor = months(start, full)
    return full + (1 if end > anchor else 0)


def tax_late_fee(base: int, due: date, paid: date) -> int:
    return rupees(Decimal(base) * min(20, part_months(due, paid) * 2) / 100)


def completed_years(start: date, on: date) -> int:
    return max(0, on.year - start.year - (on < years(start, on.year - start.year)))


def depreciated_price(price: int, first: date, on: date) -> int:
    discount = min(70, 7 * completed_years(first, on))
    return rupees(Decimal(price) * (100 - discount) / 100)


def unused_tax_refund(original_tax: int, first: date, on: date) -> int:
    end = years(first, 15)
    if on >= end:
        return 0
    remaining = max(0, (end - on).days)
    total = (end - first).days
    return rupees(Decimal(original_tax) * remaining / total, ROUND_FLOOR)


def offence_amount(code: str, vehicle_class: str, prior: bool, master: dict) -> int:
    rule = master[code]
    base = rule.get("amount_lmv", rule["amount"]) if vehicle_class in {"LMV_PRIVATE", "LMV_TRANSPORT"} else rule.get("amount_other", rule["amount"])
    if prior:
        return min(10_000, int(rule.get("repeat_amount", base * 2)))
    return int(base)


DEFAULT_OFFENCES = {
    "NO_HELMET": {"amount": 1000, "points": 2, "disqualification_months": 3},
    "SPEEDING": {"amount": 1000, "amount_lmv": 1000, "amount_other": 2000, "points": 3},
    "RED_LIGHT": {"amount": 1000, "points": 3},
    "NO_INSURANCE": {"amount": 2000, "repeat_amount": 4000, "points": 0, "document_waiver": "insurance"},
    "DRUNK_DRIVING": {"amount": 10000, "points": 5, "court": True},
    "EXPIRED_PUC": {"amount": 1000, "points": 0, "document_waiver": "puc"},
}
