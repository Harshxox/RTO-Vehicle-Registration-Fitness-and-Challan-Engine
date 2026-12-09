"""Deterministic, in-memory RTO engine. Commands are applied in file order."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from .rules import (
    CLASSES, DEFAULT_OFFENCES, PRIVATE, TRANSPORT, cesses, completed_years,
    day, depreciated_price, moment, months, offence_amount, part_months,
    quarter_after, quarter_start, quarterly_tax, road_tax, rupees,
    tax_late_fee, unused_tax_refund, years,
)


class RuleError(ValueError):
    """A command violates a business rule; the rejected command changes no state."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuleError(message)


class Engine:
    def __init__(self, config: dict | None = None):
        config = config or {}
        self.sunset = day(config.get("ev_sunset_date", "2027-01-01"))
        self.registration_fees = {"2W": 300, "LMV_PRIVATE": 600, "LMV_TRANSPORT": 1000,
                                  "HGV": 1500, "BUS": 1500, "EV": 600}
        self.registration_fees.update({kind: int(value) for kind, value in config.get("registration_fees", {}).items()})
        self.fitness_fee = int(config.get("fitness_fee", 0))
        self.permit_renewal_fee = int(config.get("permit_renewal_fee", 0))
        self.permit_fresh_fee = int(config.get("permit_fresh_fee", self.permit_renewal_fee))
        require(all(int(x) >= 0 for x in self.registration_fees.values()) and
                min(self.fitness_fee, self.permit_renewal_fee, self.permit_fresh_fee) >= 0,
                "fees must be nonnegative")
        self.offences = config["offence_master"] if "offence_master" in config else DEFAULT_OFFENCES.copy()
        require(bool(self.offences), "offence master cannot be empty")
        for code, rule in self.offences.items():
            require(bool(code) and "amount" in rule and int(rule["amount"]) >= 0 and
                    int(rule.get("points", 0)) >= 0 and
                    all(int(rule[field]) >= 0 for field in ("amount_lmv", "amount_other", "repeat_amount", "disqualification_months") if field in rule),
                    "offence master requires nonnegative amounts and points")
        self.series = list(config.get("series", ["AA"]))
        require(bool(self.series) and all(isinstance(s, str) and len(s) == 2 and all("A" <= ch <= "Z" for ch in s) for s in self.series), "series must contain two uppercase letters")
        require(len(self.series) == len(set(self.series)), "duplicate registration series")
        self.series_index = 0
        self.next_number = int(config.get("series_start_number", 1))
        require(1 <= self.next_number <= 9999, "series start number must be 0001-9999")
        self.fancy = {}
        for item in config.get("fancy_numbers", []):
            if isinstance(item, int):
                number, tier = item, 3
            else:
                number, tier = int(item["number"]), int(item["tier"])
            require(number not in self.fancy, "duplicate fancy number")
            self.fancy[number] = tier
        require(all(1 <= n <= 9999 and tier in {1, 2, 3} for n, tier in self.fancy.items()), "invalid fancy number or tier")
        self.reserves = {1: 100_000, 2: 50_000, 3: 25_000}
        self.vehicles: dict[str, dict] = {}
        self.challans: dict[str, dict] = {}
        self.licences: dict[str, dict] = {}
        self.payments: set[str] = set()
        self.issued_marks: set[str] = set()
        self.results: list[dict] = []
        self.last_command_at: datetime | None = None

    def execute(self, command: dict) -> dict:
        action = command.get("action")
        require(isinstance(action, str) and action in self.ACTIONS, f"unknown action: {action}")
        at = moment(command["date"])
        if self.last_command_at is not None:
            require(at >= self.last_command_at, "commands must be in chronological order")
        result = getattr(self, action)(command, at)
        self.last_command_at = at
        return {"action": action, "date": command["date"], "result": result}

    def _vehicle(self, command: dict) -> dict:
        key = command["vehicle_id"]
        require(key in self.vehicles, f"unknown vehicle: {key}")
        return self.vehicles[key]

    def _docs(self, v: dict, on: date) -> None:
        require(day(v["insurance_until"]) >= on, "insurance is not valid on application date")
        require(day(v["puc_until"]) >= on + timedelta(days=30), "PUC must remain valid for 30 days")

    def _blocked(self, v: dict, on: date) -> None:
        require(not any(self.challan_state(c, datetime.combine(on, time.max))["status"] == "COURT_REFERRED"
                        for c in self.challans.values() if c["vehicle_id"] == v["id"]), "vehicle blocked by court-referred challan")

    def _service(self, v: dict, on: date) -> None:
        self._blocked(v, on)
        self._docs(v, on)
        require(not (v["temporary"] and on > day(v["temp_until"])), "temporary registration expired; obtain permanent mark")

    def _allocate_mark(self) -> str:
        while True:
            if self.next_number > 9999:
                self.series_index += 1
                self.next_number = 1
                if self.series_index >= len(self.series):
                    previous = self.series[-1]
                    number = (ord(previous[0]) - 65) * 26 + (ord(previous[1]) - 65) + 1
                    require(number < 26 * 26, "registration series exhausted at ZZ")
                    self.series.append(chr(65 + number // 26) + chr(65 + number % 26))
                continue
            number = self.next_number
            self.next_number += 1
            if number in self.fancy:
                continue
            mark = f"{self.series[self.series_index]}{number:04d}"
            if mark not in self.issued_marks:
                self.issued_marks.add(mark)
                return mark

    def register(self, c: dict, at: datetime) -> dict:
        on = at.date()
        key = c["vehicle_id"]
        require(isinstance(key, str) and bool(key.strip()), "vehicle ID is required")
        require(key not in self.vehicles, "vehicle ID already registered")
        kind = c["class"]
        require(kind in CLASSES, "invalid vehicle class")
        price_value = Decimal(str(c["ex_showroom_price"]))
        gst_value = Decimal(str(c["gst"]))
        require(price_value.is_finite() and price_value > 0 and price_value == price_value.to_integral_value(), "ex-showroom price must be positive whole rupees")
        require(gst_value.is_finite() and gst_value >= 0 and gst_value == gst_value.to_integral_value(), "GST must be nonnegative whole rupees")
        price, gst = int(price_value), int(gst_value)
        require(isinstance(c["owner"], str) and bool(c["owner"].strip()), "owner is required")
        require(isinstance(c["state"], str) and bool(c["state"].strip()), "state is required")
        require(isinstance(c["fuel"], str) and bool(c["fuel"].strip()), "fuel is required")
        require(Decimal(str(c.get("engine_cc") or 0)) > 0 or Decimal(str(c.get("power_kw") or 0)) > 0,
                "positive engine cc or kW required")
        require(int(c["seats"]) > 0, "positive seat count required")
        require(Decimal(str(c["laden_tonnes"])) > 0, "positive laden tonnes required")
        require(day(c["manufacture_date"]) <= on, "manufacture date is in the future")
        require(day(c["insurance_until"]) >= on and day(c["puc_until"]) >= on + timedelta(days=30), "valid insurance and 30-day PUC required")
        v = {"id": key, "class": kind, "price": price, "gst": gst,
             "fuel": c["fuel"].upper(),
             "engine_cc": c.get("engine_cc"), "power_kw": c.get("power_kw"),
             "seats": int(c.get("seats", 0)), "laden_tonnes": str(c.get("laden_tonnes", 0)),
             "manufacture_date": c["manufacture_date"], "first_registration_date": on.isoformat(),
             "registration_date": on.isoformat(), "owner": c["owner"],
             "owner_licence": c.get("owner_licence"), "state": c["state"],
             "insurance_until": c["insurance_until"], "puc_until": c["puc_until"],
             "temporary": bool(c.get("temporary", False)), "temp_until": (on + timedelta(days=30)).isoformat(),
             "mark": None, "mark_issued_at": None, "mark_history": [],
             "initial_owner": c["owner"], "initial_state": c["state"],
             "document_history": [{"date": str(on), "insurance_until": c["insurance_until"], "puc_until": c["puc_until"]}],
             "taxes": [], "fitness": None, "fitness_records": [], "fitness_failure": None,
             "permit": None, "permit_records": [], "hypothecation": None, "financier_noc": False,
             "noc": None, "transfer_history": [], "migration_history": []}
        tax = road_tax(v, price, self.sunset, on)
        cess = cesses(v, price, on)
        charge = {"date": on.isoformat(), "type": "INITIAL_REGISTRATION", "registration_fee": self.registration_fees[kind],
                  "road_tax": tax, "cess": cess, "total": self.registration_fees[kind] + tax + sum(cess.values())}
        v["taxes"].append(charge)
        if not v["temporary"]:
            v["mark"] = self._allocate_mark()
            v["mark_issued_at"] = str(on)
            v["mark_history"].append({"date": str(on), "mark": v["mark"], "state": v["state"]})
        if kind in TRANSPORT:
            v["fitness"] = {"until": years(on, 2).isoformat(), "issued": on.isoformat(), "inspection": "NEW"}
            v["fitness_records"].append(v["fitness"].copy())
        self.vehicles[key] = v
        return {"vehicle_id": key, "mark": v["mark"], "temporary_until": v["temp_until"] if v["temporary"] else None, "charges": charge,
                "fitness_until": v["fitness"]["until"] if v["fitness"] else None}

    def permanent_registration(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        self._blocked(v, at.date())
        self._docs(v, at.date())
        require(v["temporary"] and not v["mark"], "vehicle is already permanently registered")
        v["mark"] = self._allocate_mark()
        v["mark_issued_at"] = str(at.date())
        v["mark_history"].append({"date": str(at.date()), "mark": v["mark"], "state": v["state"]})
        v["temporary"] = False
        return {"mark": v["mark"]}

    def auction(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        self._blocked(v, at.date())
        self._docs(v, at.date())
        require(v["mark"] is None, "vehicle already has a mark")
        number = int(c["number"])
        require(number in self.fancy, "number is not in fancy list")
        series = c.get("series", self.series[self.series_index])
        require(series in self.series, "unknown series")
        bid = int(c["winning_bid"])
        require(bid >= self.reserves[self.fancy[number]], "bid below tier reserve")
        mark = f"{series}{number:04d}"
        require(mark not in self.issued_marks, "mark already issued")
        self.issued_marks.add(mark)
        v["mark"] = mark
        v["mark_issued_at"] = str(at.date())
        v["mark_history"].append({"date": str(at.date()), "mark": mark, "state": v["state"]})
        v["temporary"] = False
        v["taxes"].append({"date": at.date().isoformat(), "type": "FANCY_AUCTION", "amount": bid})
        return {"mark": mark, "winning_bid": bid, "reserve": self.reserves[self.fancy[number]]}

    def update_documents(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        require("insurance_until" in c or "puc_until" in c, "at least one document date required")
        for name in ("insurance_until", "puc_until"):
            if name in c:
                day(c[name])
        for name in ("insurance_until", "puc_until"):
            if name in c:
                v[name] = c[name]
        v["document_history"].append({"date": str(at.date()), "insurance_until": v["insurance_until"], "puc_until": v["puc_until"]})
        return {"insurance_until": v["insurance_until"], "puc_until": v["puc_until"]}

    def pay_transport_tax(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        self._service(v, at.date())
        require(v["class"] in TRANSPORT, "quarterly tax applies only to transport vehicles")
        start = quarter_start(day(c["quarter_start"]))
        require(start.isoformat() == c["quarter_start"], "quarter_start must be first day of calendar quarter")
        require(start >= quarter_start(day(v["registration_date"])), "quarter predates registration")
        require(not any(x.get("type") == "QUARTERLY" and x["quarter_start"] == str(start) for x in v["taxes"]), "quarter already paid")
        base = quarterly_tax(v)
        # First quarter may be paid on registration day; later quarters are due at their start.
        due = max(start, day(v["registration_date"]))
        fee = tax_late_fee(base, due, at.date())
        charge = {"date": at.date().isoformat(), "type": "QUARTERLY", "quarter_start": str(start),
                  "base": base, "late_fee": fee, "total": base + fee}
        v["taxes"].append(charge)
        return charge

    def _unpaid_quarters(self, v: dict, on: date) -> list[str]:
        if v["class"] not in TRANSPORT:
            return []
        first = quarter_start(day(v["registration_date"]))
        paid = {x["quarter_start"] for x in v["taxes"] if x.get("type") == "QUARTERLY" and day(x["date"]) <= on}
        out = []
        current = first
        while current <= on:
            if str(current) not in paid:
                out.append(str(current))
            current = quarter_after(current)
        return out

    def _fitness_valid(self, v: dict, on: date) -> bool:
        if v["class"] in PRIVATE and on < years(day(v["first_registration_date"]), 15):
            return True
        return bool(v["fitness"] and day(v["fitness"]["until"]) >= on)

    def fitness_inspection(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        applied = day(c.get("application_date", on))
        require(applied <= on, "fitness application cannot follow inspection")
        self._service(v, on)
        if v["class"] in TRANSPORT:
            require(len(self._unpaid_quarters(v, on)) < 2, "two unpaid tax quarters block fitness")
        else:
            require(on >= years(day(v["first_registration_date"]), 15), "private fitness starts after 15 years")
        previous = day(v["fitness"]["until"]) if v["fitness"] else years(day(v["first_registration_date"]), 15)
        require(applied >= previous - timedelta(days=60), "fitness renewal is more than 60 days early")
        outcome = c["result"].upper()
        require(outcome in {"PASS", "FAIL"}, "inspection result must be PASS or FAIL")
        free_retest = bool(v["fitness_failure"] and not v["fitness_failure"]["used"] and
                           on <= day(v["fitness_failure"]["date"]) + timedelta(days=15))
        if outcome == "FAIL":
            if free_retest:
                v["fitness_failure"]["used"] = True
            else:
                v["fitness_failure"] = {"date": str(on), "used": False}
            return {"result": "FAIL", "free_retest": free_retest, "fee": 0 if free_retest else self.fitness_fee}
        if free_retest:
            v["fitness_failure"]["used"] = True
        late_fee = min(5000, max(0, (applied - previous).days) * 50)
        period = 1 if v["class"] in TRANSPORT else 5
        new_until = years(previous if applied <= previous else on, period)
        v["fitness"] = {"issued": str(on), "until": str(new_until), "inspection": "PASS", "late_fee": late_fee}
        v["fitness_records"].append(v["fitness"].copy())
        v["fitness_failure"] = None
        green = cesses(v, v["price"], on, True)["green"] if v["class"] in PRIVATE else 0
        if green:
            v["taxes"].append({"date": str(on), "type": "GREEN_RENEWAL", "amount": green})
        return {"result": "PASS", "free_retest": free_retest, "fitness_until": str(new_until),
                "late_fee": late_fee, "fee": 0 if free_retest else self.fitness_fee, "green_tax": green}

    def permit(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        self._service(v, on)
        require(v["class"] in TRANSPORT, "permits are for transport vehicles")
        require(self._fitness_valid(v, on), "valid fitness required")
        require(not self._unpaid_quarters(v, on), "unpaid tax blocks permit")
        kind = c.get("permit_type", v["permit"]["type"] if v["permit"] else None)
        require(kind in {"CONTRACT", "STAGE", "GOODS"}, "invalid permit type")
        old = v["permit"]
        if old and on <= months(day(old["until"]), 6):
            valid_until = years(day(old["until"]), 5)
            fee = self.permit_renewal_fee
            mode = "RENEWAL"
        else:
            valid_until = years(on, 5)
            fee = 2 * self.permit_renewal_fee if old else self.permit_fresh_fee
            mode = "FRESH_AFTER_LAPSE" if old else "FRESH"
        v["permit"] = {"type": kind, "issued": str(on), "until": str(valid_until),
                       "authorisation_until": str(years(on, 1)), "history": (old or {}).get("history", []) + [{"date": str(on), "mode": mode, "fee": fee}]}
        v["permit_records"].append({k: v["permit"][k] for k in ("type", "issued", "until", "authorisation_until")})
        return {"type": kind, "mode": mode, "valid_until": str(valid_until), "authorisation_until": str(years(on, 1)), "fee": fee}

    def permit_authorisation(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        self._service(v, on)
        require(v["permit"] is not None and day(v["permit"]["until"]) >= on, "valid permit required")
        require(self._fitness_valid(v, on) and not self._unpaid_quarters(v, on), "fitness and paid tax required")
        previous = day(v["permit"]["authorisation_until"])
        v["permit"]["authorisation_until"] = str(years(max(previous, on), 1))
        v["permit_records"].append({**{k: v["permit"][k] for k in ("type", "issued", "until", "authorisation_until")}, "recorded": str(on)})
        return {"authorisation_until": v["permit"]["authorisation_until"]}

    def add_hypothecation(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        self._service(v, at.date())
        require(not v["hypothecation"], "hypothecation already exists")
        v["hypothecation"] = c["financier"]
        v["financier_noc"] = False
        return {"financier": v["hypothecation"]}

    def financier_noc(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        require(v["hypothecation"] == c["financier"], "financier does not match")
        v["financier_noc"] = True
        return {"financier_noc": True}

    def terminate_hypothecation(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        self._service(v, at.date())
        require(v["hypothecation"] and v["financier_noc"], "financier NOC required")
        v["hypothecation"] = None
        v["financier_noc"] = False
        return {"hypothecation": None}

    def transfer(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        self._service(v, on)
        require(not v["hypothecation"], "hypothecated vehicle cannot transfer")
        sale = day(c["sale_date"])
        require(day(v["registration_date"]) <= sale <= on, "invalid sale date")
        outstanding = sum(self.challan_state(x, at)["amount_due"] for x in self.challans.values()
                          if x["vehicle_id"] == v["id"] and self.challan_state(x, at)["status"] not in {"PAID", "DISMISSED", "WAIVED"})
        require(outstanding <= 2000, "pending challans exceed Rs 2,000")
        fee = 150 if v["class"] == "2W" else 500
        delayed_from = sale + timedelta(days=30)
        late = 300 * part_months(delayed_from, on)
        prior_owner = v["owner"]
        v["owner"] = c["new_owner"]
        v["owner_licence"] = c.get("new_owner_licence")
        entry = {"date": str(on), "sale_date": str(sale), "from": prior_owner, "to": v["owner"], "fee": fee, "late_fee": late}
        v["transfer_history"].append(entry)
        return entry

    def issue_noc(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        self._service(v, on)
        require(v["mark"] is not None, "permanent registration required for NOC")
        require(not self._unpaid_quarters(v, on), "unpaid transport tax blocks NOC")
        require(not any(self.challan_state(x, at)["status"] not in {"PAID", "DISMISSED", "WAIVED"}
                        for x in self.challans.values() if x["vehicle_id"] == v["id"]), "pending challans block NOC")
        require(v["noc"] is None, "NOC already issued")
        require(c["new_state"] != v["state"], "new state must differ")
        v["noc"] = {"issued": str(on), "from_state": v["state"], "new_state": c["new_state"], "used": False, "confirmed": False}
        return v["noc"].copy()

    def migrate(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        self._service(v, on)
        noc = v["noc"]
        require(noc is not None and not noc["used"], "unused NOC required")
        require(c["new_state"] == noc["new_state"], "NOC state mismatch")
        require(v["mark"] is not None, "permanent registration required for migration")
        price = depreciated_price(v["price"], day(v["first_registration_date"]), on)
        tax = road_tax(v, price, self.sunset, on)
        cess = cesses(v, price, on, True)
        old_mark = v["mark"]
        new_mark = self._allocate_mark()
        charge = {"date": str(on), "type": "MIGRATION", "depreciated_price": price,
                  "road_tax": tax, "cess": cess, "total": tax + sum(cess.values()), "new_state": c["new_state"],
                  "previous_mark": old_mark, "new_mark": new_mark}
        v["taxes"].append(charge)
        v["state"] = c["new_state"]
        v["mark"] = new_mark
        v["mark_issued_at"] = str(on)
        v["mark_history"].append({"date": str(on), "mark": new_mark, "state": v["state"]})
        noc["used"] = True
        noc["utilised"] = str(on)
        v["migration_history"].append(charge)
        return charge

    def confirm_noc_utilisation(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        noc = v["noc"]
        require(noc is not None and noc["used"] and not noc["confirmed"], "used, unconfirmed NOC required")
        require(at.date() <= months(day(noc["issued"]), 12), "confirmation is later than 12 months")
        original = next(x["road_tax"] for x in v["taxes"] if x["type"] == "INITIAL_REGISTRATION")
        refund = unused_tax_refund(original, day(v["first_registration_date"]), day(noc["utilised"]))
        noc["confirmed"] = True
        noc["refund"] = refund
        v["taxes"].append({"date": str(at.date()), "type": "OLD_STATE_REFUND", "amount": refund})
        return {"refund": refund, "old_state": noc["from_state"]}

    def issue_challan(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        key = c["challan_id"]
        code = c["offence_code"]
        require(key not in self.challans, "challan ID already exists")
        require(code in self.offences, "unknown offence code")
        prior = any(x["vehicle_id"] == v["id"] and x["offence_code"] == code
                    and months(day(x["issued_at"]), 12) >= at.date() and moment(x["issued_at"]) < at
                    and x.get("resolution") not in {"DISMISSED", "WAIVED"} for x in self.challans.values())
        amount = offence_amount(code, v["class"], prior, self.offences)
        evidence = c.get("evidence", "OFFICER").upper()
        require(evidence in {"OFFICER", "CAMERA"}, "evidence must be OFFICER or CAMERA")
        licence = c.get("driver_licence")
        record = {"id": key, "vehicle_id": v["id"], "offence_code": code, "issued_at": at.isoformat(),
                  "base_amount": amount, "repeat": prior, "evidence": evidence,
                  "driver_licence": licence, "owner_licence_at_issue": v["owner_licence"],
                  "owner": v["owner"], "nomination": None, "contest_at": None, "decision_at": None,
                  "resolution": None, "resolved_at": None, "paid_amount": 0, "payment_ref": None, "history": [{"at": at.isoformat(), "status": "ISSUED"}]}
        self.challans[key] = record
        return {"challan_id": key, "amount": amount, "repeat": prior,
                "status": self.challan_state(record, at)["status"]}

    def _challan(self, c: dict) -> dict:
        key = c["challan_id"]
        require(key in self.challans, f"unknown challan: {key}")
        return self.challans[key]

    def _pause(self, ch: dict, at: datetime) -> timedelta:
        if not ch["contest_at"]:
            return timedelta(0)
        start = moment(ch["contest_at"])
        finish = min(at, start + timedelta(days=30),
                     moment(ch["decision_at"]) if ch["decision_at"] else start + timedelta(days=30))
        return max(timedelta(0), finish - start)

    def challan_state(self, ch: dict, at: datetime) -> dict:
        issued = moment(ch["issued_at"])
        if at < issued:
            return {"status": "NOT_ISSUED", "amount_due": 0, "age_days": 0}
        if ch["resolution"] and moment(ch["resolved_at"]) <= at:
            return {"status": ch["resolution"], "amount_due": 0, "age_days": (at.date() - issued.date()).days}
        effective = at - self._pause(ch, at)
        age = (effective.date() - issued.date()).days
        rule = self.offences[ch["offence_code"]]
        if rule.get("court") or age >= 91:
            status = "COURT_REFERRED"
        elif age >= 61:
            status = "ESCALATED"
        else:
            status = "ISSUED"
        amount = ch["base_amount"] + (rupees(Decimal(ch["base_amount"]) * Decimal("0.5")) if age >= 61 and not rule.get("court") else 0)
        return {"status": status, "amount_due": amount, "age_days": age}

    def _status_history(self, ch: dict, at: datetime) -> list[dict]:
        """Merge recorded actions with time-driven escalation and court events."""
        issued = moment(ch["issued_at"])
        end = min(at, moment(ch["resolved_at"])) if ch["resolved_at"] else at
        events = [x for x in ch["history"] if moment(x["at"]) <= at]
        if self.offences[ch["offence_code"]].get("court"):
            events.append({"at": issued.isoformat(), "status": "COURT_REFERRED"})
        else:
            for age, status in ((61, "ESCALATED"), (91, "COURT_REFERRED")):
                transition = datetime.combine(issued.date() + timedelta(days=age), time.min)
                if ch["contest_at"] and moment(ch["contest_at"]) < transition:
                    start = moment(ch["contest_at"])
                    finish = min(end, start + timedelta(days=30),
                                 moment(ch["decision_at"]) if ch["decision_at"] else start + timedelta(days=30))
                    transition += max(timedelta(0), finish - start)
                if transition <= end:
                    events.append({"at": transition.isoformat(), "status": status})
        return sorted(events, key=lambda x: x["at"])

    def contest_challan(self, c: dict, at: datetime) -> dict:
        ch = self._challan(c)
        require(ch["contest_at"] is None, "challan already contested")
        require(self.challan_state(ch, at)["status"] in {"ISSUED", "ESCALATED"}, "challan cannot be contested")
        ch["contest_at"] = at.isoformat()
        ch["history"].append({"at": at.isoformat(), "status": "CONTESTED"})
        return {"frozen_until": (at + timedelta(days=30)).isoformat()}

    def decide_challan(self, c: dict, at: datetime) -> dict:
        ch = self._challan(c)
        require(ch["contest_at"] and not ch["decision_at"], "no pending contest")
        decision = c["decision"].upper()
        require(decision in {"UPHOLD", "DISMISS"}, "decision must be UPHOLD or DISMISS")
        ch["decision_at"] = at.isoformat()
        if decision == "DISMISS":
            ch["resolution"] = "DISMISSED"
            ch["resolved_at"] = at.isoformat()
        ch["history"].append({"at": at.isoformat(), "status": ch["resolution"] or "UPHELD"})
        return self.challan_state(ch, at)

    def nominate_driver(self, c: dict, at: datetime) -> dict:
        ch = self._challan(c)
        require(ch["evidence"] == "CAMERA" and not ch["driver_licence"], "nomination applies only to unidentified camera offence")
        require(ch["nomination"] is None, "driver already nominated")
        require(at.date() <= day(ch["issued_at"]) + timedelta(days=15), "15-day nomination window has passed")
        require(isinstance(c["driver_licence"], str) and bool(c["driver_licence"].strip()), "driver licence is required")
        ch["nomination"] = c["driver_licence"]
        ch["history"].append({"at": at.isoformat(), "status": "DRIVER_NOMINATED", "licence": c["driver_licence"]})
        return {"assigned_licence": ch["nomination"]}

    def produce_document(self, c: dict, at: datetime) -> dict:
        ch = self._challan(c)
        rule = self.offences[ch["offence_code"]]
        require(rule.get("document_waiver") == c.get("document_type"), "document type does not waive this offence")
        require(ch["resolution"] is None, "challan already resolved")
        require(at.date() <= day(ch["issued_at"]) + timedelta(days=15), "15-day document window has passed")
        valid_from, valid_until = day(c["valid_from"]), day(c["valid_until"])
        require(valid_from <= day(ch["issued_at"]) <= valid_until, "document was not valid on offence date")
        ch["resolution"] = "WAIVED"
        ch["resolved_at"] = at.isoformat()
        ch["history"].append({"at": at.isoformat(), "status": "WAIVED", "document_type": c["document_type"]})
        return {"status": "WAIVED", "amount_due": 0}

    def pay_challan(self, c: dict, at: datetime) -> dict:
        ch = self._challan(c)
        state = self.challan_state(ch, at)
        require(state["status"] in {"ISSUED", "ESCALATED"}, "challan requires court resolution or is already closed")
        reference = c["payment_ref"]
        require(reference not in self.payments, "payment reference already reconciled")
        amount = int(c["amount"])
        require(amount == state["amount_due"], f"payment must equal Rs {state['amount_due']}")
        ch["resolution"] = "PAID"
        ch["resolved_at"] = at.isoformat()
        ch["paid_amount"] = amount
        ch["payment_ref"] = reference
        ch["history"].append({"at": at.isoformat(), "status": "PAID", "amount": amount, "payment_ref": reference})
        self.payments.add(reference)
        return {"status": "PAID", "reconciled_amount": amount}

    def court_resolve(self, c: dict, at: datetime) -> dict:
        ch = self._challan(c)
        require(self.challan_state(ch, at)["status"] == "COURT_REFERRED", "challan is not court-referred")
        disposition = c["disposition"].upper()
        require(disposition in {"PAID", "DISMISSED"}, "court disposition must be PAID or DISMISSED")
        if disposition == "PAID":
            reference = c["payment_ref"]
            require(reference not in self.payments, "payment reference already reconciled")
            require(int(c["amount"]) >= 0, "invalid court amount")
            ch["paid_amount"] = int(c["amount"])
            ch["payment_ref"] = reference
            self.payments.add(reference)
        ch["resolution"] = disposition
        ch["resolved_at"] = at.isoformat()
        ch["history"].append({"at": at.isoformat(), "status": disposition, "court": True})
        return {"status": disposition, "amount": ch["paid_amount"]}

    def _point_owner(self, ch: dict, on: date) -> tuple[str | None, date | None]:
        if ch["resolution"] in {"DISMISSED", "WAIVED"} and day(ch["resolved_at"]) <= on:
            return None, None
        issue = day(ch["issued_at"])
        if ch["driver_licence"]:
            return ch["driver_licence"], issue
        if ch["nomination"]:
            return ch["nomination"], issue
        if ch["evidence"] == "CAMERA" and on > issue + timedelta(days=15):
            return ch["owner_licence_at_issue"], issue + timedelta(days=16)
        return None, None

    def licence_report(self, c: dict, at: datetime) -> dict:
        licence = c["licence"]
        on = at.date()
        events = []
        disqualified_until = None
        for ch in self.challans.values():
            if day(ch["issued_at"]) > on:
                continue
            owner, effective = self._point_owner(ch, on)
            if owner != licence or effective is None or effective > on:
                continue
            rule = self.offences[ch["offence_code"]]
            points = int(rule.get("points", 0))
            if points:
                events.append((effective, ch["id"], points))
            if rule.get("disqualification_months"):
                end = months(effective, int(rule["disqualification_months"]))
                disqualified_until = max(disqualified_until or end, end)
        events.sort()
        suspensions = []
        for index, (event_date, _, added) in enumerate(events):
            before = sum(points for d, _, points in events[:index] if d >= months(event_date, -24))
            current = before + added
            if before < 12 <= current and not any(s["from"] <= event_date < s["until"] for s in suspensions):
                recent = [s for s in suspensions if event_date <= years(s["from"], 5)]
                suspensions.append({"from": event_date, "until": months(event_date, 6), "revoked": bool(recent)})
        active_points = sum(points for d, _, points in events if months(on, -24) <= d <= on)
        revoked = any(s["revoked"] and s["from"] <= on for s in suspensions)
        suspended = any(s["from"] <= on < s["until"] for s in suspensions)
        disqualified = bool(disqualified_until and on < disqualified_until)
        return {"licence": licence, "on": str(on), "points": active_points,
                "status": "REVOKED" if revoked else "SUSPENDED" if suspended else "DISQUALIFIED" if disqualified else "VALID",
                "suspensions": [{"from": str(s["from"]), "until": str(s["until"]), "revoked": s["revoked"]} for s in suspensions],
                "disqualified_until": str(disqualified_until) if disqualified_until else None}

    def dossier(self, c: dict, at: datetime) -> dict:
        v = self._vehicle(c)
        on = at.date()
        owner = v["initial_owner"]
        for entry in v["transfer_history"]:
            if day(entry["date"]) <= on:
                owner = entry["to"]
        state = v["initial_state"]
        for entry in v["migration_history"]:
            if day(entry["date"]) <= on:
                state = entry["new_state"]
        docs = next(x for x in reversed(v["document_history"]) if day(x["date"]) <= on)
        fitness = next((x for x in reversed(v["fitness_records"]) if day(x["issued"]) <= on), None)
        permit = next((x for x in reversed(v["permit_records"]) if day(x.get("recorded", x["issued"])) <= on), None)
        mark_entry = next((x for x in reversed(v["mark_history"]) if day(x["date"]) <= on), None)
        mark = mark_entry["mark"] if mark_entry else None
        challans = [{"id": x["id"], "offence_code": x["offence_code"], **self.challan_state(x, at),
                     "history": self._status_history(x, at)} for x in self.challans.values()
                    if x["vehicle_id"] == v["id"] and day(x["issued_at"]) <= on]
        non_compliant = bool(mark is None and on > day(v["temp_until"]))
        blocked = any(x["status"] == "COURT_REFERRED" for x in challans)
        return {"vehicle_id": v["id"], "mark": mark, "class": v["class"], "owner": owner,
                "state": state, "status": "BLOCKED" if blocked else "NON_COMPLIANT" if non_compliant else "ACTIVE",
                "insurance_until": docs["insurance_until"], "puc_until": docs["puc_until"],
                "fitness_until": fitness["until"] if fitness else None,
                "permit": permit, "unpaid_quarters": self._unpaid_quarters(v, on),
                "taxes": [x for x in v["taxes"] if day(x["date"]) <= on], "challans": challans,
                "transfers": [x for x in v["transfer_history"] if day(x["date"]) <= on],
                "migrations": [x for x in v["migration_history"] if day(x["date"]) <= on],
                "mark_history": [x for x in v["mark_history"] if day(x["date"]) <= on]}

    def registration_register(self, c: dict, at: datetime) -> dict:
        on = day(c.get("report_date", at.date()))
        require(on <= at.date(), "report date is in the future")
        rows = [{k: self.dossier({"vehicle_id": v["id"]}, datetime.combine(on, time.max))[k]
                 for k in ("vehicle_id", "mark", "owner", "class", "state")}
                for v in self.vehicles.values() if day(v["registration_date"]) == on]
        return {"report_date": str(on), "count": len(rows), "vehicles": sorted(rows, key=lambda x: x["vehicle_id"])}

    def challan_ageing(self, c: dict, at: datetime) -> dict:
        on = day(c.get("report_date", at.date()))
        require(on <= at.date(), "report date is in the future")
        check = datetime.combine(on, time.max)
        rows = [{"challan_id": x["id"], "vehicle_id": x["vehicle_id"], **self.challan_state(x, check)}
                for x in self.challans.values() if day(x["issued_at"]) <= on]
        return {"report_date": str(on), "challans": sorted(rows, key=lambda x: x["challan_id"])}

    ACTIONS = {"register", "permanent_registration", "auction", "update_documents", "pay_transport_tax",
               "fitness_inspection", "permit", "permit_authorisation", "add_hypothecation", "financier_noc",
               "terminate_hypothecation", "transfer", "issue_noc", "migrate", "confirm_noc_utilisation",
               "issue_challan", "contest_challan", "decide_challan", "nominate_driver", "produce_document",
               "pay_challan", "court_resolve", "dossier", "registration_register", "challan_ageing", "licence_report"}
