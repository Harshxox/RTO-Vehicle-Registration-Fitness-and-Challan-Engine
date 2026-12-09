"""Week 3 rule and boundary tests that complement the core-flow tests."""

import unittest
from datetime import datetime

from rto import Engine, RuleError


CONFIG = {"ev_sunset_date": "2026-06-01", "series": ["KA", "KB"],
          "fitness_fee": 500, "permit_fresh_fee": 2000, "permit_renewal_fee": 1000}


def vehicle(key="V", kind="LMV_PRIVATE", on="2026-01-01", price=500000, **changes):
    command = {"action": "register", "date": on, "vehicle_id": key, "class": kind,
               "ex_showroom_price": price, "gst": 90000, "fuel": "ELECTRIC" if kind == "EV" else "PETROL",
               "engine_cc": 1200, "seats": 4, "laden_tonnes": 5,
               "manufacture_date": "2015-01-01" if on < "2026-01-01" else "2025-01-01",
               "owner": "Owner", "owner_licence": "DL-OWNER", "state": "KA",
               "insurance_until": "2050-01-01", "puc_until": "2050-01-01"}
    command.update(changes)
    return command


def run(engine, action, on, **values):
    return engine.execute({"action": action, "date": on, **values})["result"]


class Week3RuleTests(unittest.TestCase):
    def test_br01_registration_rejects_incomplete_and_invalid_values(self):
        for changes in ({"gst": -1}, {"engine_cc": 0}, {"seats": 0}, {"laden_tonnes": 0},
                        {"owner": ""}, {"class": "UNKNOWN"}, {"ex_showroom_price": 50000.5}):
            e = Engine(CONFIG)
            with self.subTest(changes=changes), self.assertRaises((RuleError, ValueError)):
                e.execute(vehicle(**changes))
            self.assertEqual(e.vehicles, {})
        with self.assertRaises(RuleError):
            Engine({"series": ["KA"], "series_start_number": 0})
        with self.assertRaises(RuleError):
            Engine({"series": ["KA", "KA"]})
        with self.assertRaises(RuleError):
            Engine({"fancy_numbers": [2, 2]})
        with self.assertRaises(RuleError):
            Engine({"registration_fees": {"2W": -1}})
        incomplete = vehicle()
        del incomplete["gst"]
        with self.assertRaises(KeyError):
            Engine(CONFIG).execute(incomplete)

    def test_br02_br03_full_slab_edges_and_gst_exclusion(self):
        e = Engine(CONFIG)
        values = [("2W", 50000, 5000), ("2W", 100000, 12000), ("2W", 100001, 18000),
                  ("LMV_PRIVATE", 500000, 65000), ("LMV_PRIVATE", 1000000, 140000),
                  ("LMV_PRIVATE", 2000000, 340000), ("LMV_PRIVATE", 2000001, 360000)]
        for i, (kind, price, expected) in enumerate(values):
            result = e.execute(vehicle(f"V{i}", kind, price=price, gst=1_000_000))["result"]
            self.assertEqual(result["charges"]["road_tax"], expected)

    def test_br05_br07_cess_and_transport_class_rates(self):
        e = Engine(CONFIG)
        diesel = e.execute(vehicle("D", price=2_000_001, fuel="DIESEL"))["result"]["charges"]
        self.assertEqual(diesel["cess"], {"diesel": 40000, "luxury": 20000, "green": 0})
        hgv = e.execute(vehicle("H", "HGV", laden_tonnes="10.01"))["result"]
        bus = e.execute(vehicle("B", "BUS", seats=3))["result"]
        lmv = e.execute(vehicle("L", "LMV_TRANSPORT", seats=3))["result"]
        self.assertEqual(run(e, "pay_transport_tax", "2026-01-01", vehicle_id="H", quarter_start="2026-01-01")["base"], 2510)
        self.assertEqual(run(e, "pay_transport_tax", "2026-01-01", vehicle_id="B", quarter_start="2026-01-01")["base"], 1880)
        self.assertEqual(run(e, "pay_transport_tax", "2026-01-01", vehicle_id="L", quarter_start="2026-01-01")["base"], 1130)
        self.assertEqual((hgv["charges"]["road_tax"], bus["charges"]["road_tax"], lmv["charges"]["road_tax"]), (0, 0, 0))

    def test_br04_br06_ev_exemption_and_private_green_renewal(self):
        e = Engine(CONFIG)
        ev = e.execute(vehicle("E", "EV", on="2010-01-01", price=2_500_000,
                               manufacture_date="2009-01-01"))["result"]
        e.execute(vehicle("L", "LMV_PRIVATE", on="2010-01-01", manufacture_date="2009-01-01"))
        self.assertEqual(ev["charges"]["cess"], {"diesel": 0, "luxury": 0, "green": 0})
        self.assertEqual(run(e, "fitness_inspection", "2025-01-01", vehicle_id="E", result="PASS")["green_tax"], 0)
        self.assertEqual(run(e, "fitness_inspection", "2025-01-01", vehicle_id="L", result="PASS")["green_tax"], 5000)

    def test_br10_all_fancy_reserve_tiers(self):
        e = Engine({**CONFIG, "fancy_numbers": [{"number": 2, "tier": 1}, {"number": 3, "tier": 2}, {"number": 4, "tier": 3}]})
        for i in range(3):
            e.execute(vehicle(f"F{i}", "2W", temporary=True))
        for i, (number, reserve) in enumerate(((2, 100000), (3, 50000), (4, 25000))):
            with self.assertRaises(RuleError):
                run(e, "auction", "2026-01-02", vehicle_id=f"F{i}", number=number, winning_bid=reserve - 1)
            result = run(e, "auction", "2026-01-02", vehicle_id=f"F{i}", number=number, winning_bid=reserve)
            self.assertEqual((result["mark"], result["reserve"]), (f"KA{number:04d}", reserve))

    def test_br13_on_time_application_preserves_anniversary_after_inspection(self):
        e = Engine(CONFIG)
        e.execute(vehicle("T", "LMV_TRANSPORT"))
        for year in (2026, 2027, 2028):
            for month in (1, 4, 7, 10):
                stamp = f"{year}-{month:02d}-01"
                if stamp > "2028-01-01":
                    break
                run(e, "pay_transport_tax", stamp, vehicle_id="T", quarter_start=stamp)
        with self.assertRaises(RuleError):
            run(e, "fitness_inspection", "2028-01-02", vehicle_id="T", application_date="2027-11-01", result="PASS")
        result = run(e, "fitness_inspection", "2028-01-02", vehicle_id="T", application_date="2027-11-02", result="PASS")
        self.assertEqual((result["late_fee"], result["fitness_until"]), (0, "2029-01-01"))

    def test_br14_free_retest_expires_after_15_days(self):
        e = Engine(CONFIG)
        e.execute(vehicle("W", "2W", on="2010-01-01", manufacture_date="2009-01-01"))
        run(e, "fitness_inspection", "2025-01-01", vehicle_id="W", result="FAIL")
        result = run(e, "fitness_inspection", "2025-01-17", vehicle_id="W", result="PASS")
        self.assertFalse(result["free_retest"])
        self.assertEqual(result["fee"], 500)

    def test_br15_br16_permit_lapse_after_six_months(self):
        e = Engine(CONFIG)
        e.execute(vehicle("T", "LMV_TRANSPORT", on="2020-01-01", manufacture_date="2019-01-01"))
        for year in range(2020, 2026):
            for month in (1, 4, 7, 10):
                stamp = f"{year}-{month:02d}-01"
                if stamp > "2025-07-01":
                    break
                run(e, "pay_transport_tax", stamp, vehicle_id="T", quarter_start=stamp)
                if year == 2020 and month == 1:
                    self.assertEqual(run(e, "permit", stamp, vehicle_id="T", permit_type="CONTRACT")["valid_until"], "2025-01-01")
                elif month == 1 and year >= 2022:
                    run(e, "fitness_inspection", stamp, vehicle_id="T", result="PASS")
        late = run(e, "permit", "2025-07-02", vehicle_id="T", permit_type="CONTRACT")
        self.assertEqual((late["mode"], late["fee"], late["valid_until"]), ("FRESH_AFTER_LAPSE", 2000, "2030-07-02"))

    def test_br16_permit_requires_paid_tax_and_valid_documents(self):
        e = Engine(CONFIG)
        e.execute(vehicle("T", "LMV_TRANSPORT", insurance_until="2026-01-01"))
        with self.assertRaises(RuleError):
            run(e, "permit", "2026-01-01", vehicle_id="T", permit_type="GOODS")
        run(e, "pay_transport_tax", "2026-01-01", vehicle_id="T", quarter_start="2026-01-01")
        with self.assertRaises(RuleError):
            run(e, "permit", "2026-01-02", vehicle_id="T", permit_type="GOODS")
        run(e, "update_documents", "2026-01-02", vehicle_id="T", insurance_until="2027-01-01")
        self.assertEqual(run(e, "permit", "2026-01-02", vehicle_id="T", permit_type="GOODS")["type"], "GOODS")

    def test_br17_br18_pending_challan_threshold_and_2w_fee(self):
        e = Engine(CONFIG)
        e.execute(vehicle("B", "2W"))
        run(e, "issue_challan", "2026-01-02", challan_id="C1", vehicle_id="B", offence_code="SPEEDING")
        allowed = run(e, "transfer", "2026-01-31", vehicle_id="B", sale_date="2026-01-01", new_owner="Buyer")
        self.assertEqual((allowed["fee"], allowed["late_fee"]), (150, 0))
        run(e, "issue_challan", "2026-02-01", challan_id="C2", vehicle_id="B", offence_code="RED_LIGHT")
        with self.assertRaises(RuleError):
            run(e, "transfer", "2026-02-02", vehicle_id="B", sale_date="2026-02-01", new_owner="Next")

    def test_br20_noc_requires_tax_and_no_pending_challans(self):
        e = Engine(CONFIG)
        e.execute(vehicle("T", "LMV_TRANSPORT"))
        with self.assertRaises(RuleError):
            run(e, "issue_noc", "2026-01-01", vehicle_id="T", new_state="TN")
        run(e, "pay_transport_tax", "2026-01-01", vehicle_id="T", quarter_start="2026-01-01")
        run(e, "issue_challan", "2026-01-02", challan_id="C", vehicle_id="T", offence_code="RED_LIGHT")
        with self.assertRaises(RuleError):
            run(e, "issue_noc", "2026-01-02", vehicle_id="T", new_state="TN")
        run(e, "pay_challan", "2026-01-02", challan_id="C", amount=1000, payment_ref="P")
        self.assertEqual(run(e, "issue_noc", "2026-01-02", vehicle_id="T", new_state="TN")["new_state"], "TN")

    def test_br22_refund_confirmation_12_month_deadline(self):
        for confirmation, accepted in (("2027-01-01", True), ("2027-01-02", False)):
            e = Engine(CONFIG)
            e.execute(vehicle("M", on="2016-01-01"))
            run(e, "issue_noc", "2026-01-01", vehicle_id="M", new_state="TN")
            run(e, "migrate", "2026-01-01", vehicle_id="M", new_state="TN")
            if accepted:
                self.assertGreater(run(e, "confirm_noc_utilisation", confirmation, vehicle_id="M")["refund"], 0)
            else:
                with self.assertRaises(RuleError):
                    run(e, "confirm_noc_utilisation", confirmation, vehicle_id="M")

    def test_br23_dismissal_and_12_month_repeat_window(self):
        e = Engine(CONFIG)
        e.execute(vehicle())
        first = run(e, "issue_challan", "2026-01-02", challan_id="A", vehicle_id="V", offence_code="SPEEDING")
        run(e, "contest_challan", "2026-01-03", challan_id="A")
        run(e, "decide_challan", "2026-01-04", challan_id="A", decision="DISMISS")
        second = run(e, "issue_challan", "2026-01-05", challan_id="B", vehicle_id="V", offence_code="SPEEDING")
        third = run(e, "issue_challan", "2026-01-05T10:00:00", challan_id="C", vehicle_id="V", offence_code="SPEEDING")
        outside = run(e, "issue_challan", "2027-01-06", challan_id="D", vehicle_id="V", offence_code="SPEEDING")
        self.assertEqual([x["amount"] for x in (first, second, third, outside)], [1000, 1000, 2000, 1000])

    def test_br23_supplied_offence_master_replaces_defaults(self):
        master = {f"CUSTOM_{i}": {"amount": 100 + i, "points": i % 5} for i in range(12)}
        e = Engine({**CONFIG, "offence_master": master})
        e.execute(vehicle())
        self.assertEqual(len(e.offences), 12)
        issued = run(e, "issue_challan", "2026-01-02", challan_id="C", vehicle_id="V",
                     offence_code="CUSTOM_4", driver_licence="DL-OWNER")
        self.assertEqual(issued["amount"], 104)
        self.assertEqual(run(e, "licence_report", "2026-01-02", licence="DL-OWNER")["points"], 4)
        with self.assertRaises(RuleError):
            run(e, "issue_challan", "2026-01-03", challan_id="D", vehicle_id="V", offence_code="SPEEDING")

    def test_br24_day_60_61_payment_and_court_stop(self):
        e = Engine(CONFIG)
        e.execute(vehicle())
        run(e, "issue_challan", "2026-01-01", challan_id="A", vehicle_id="V", offence_code="RED_LIGHT")
        run(e, "issue_challan", "2026-01-01", challan_id="B", vehicle_id="V", offence_code="SPEEDING")
        self.assertEqual(run(e, "pay_challan", "2026-03-02T23:59:00", challan_id="A", amount=1000, payment_ref="P1")["reconciled_amount"], 1000)
        self.assertEqual(run(e, "pay_challan", "2026-03-03", challan_id="B", amount=1500, payment_ref="P2")["reconciled_amount"], 1500)
        run(e, "issue_challan", "2026-03-04", challan_id="C", vehicle_id="V", offence_code="RED_LIGHT")
        state = e.challan_state(e.challans["C"], datetime(2026, 7, 1))
        self.assertEqual((state["status"], state["amount_due"]), ("COURT_REFERRED", 3000))

    def test_br25_contest_freezes_clock_and_uphold_resumes(self):
        e = Engine(CONFIG)
        e.execute(vehicle())
        run(e, "issue_challan", "2026-01-01", challan_id="C", vehicle_id="V", offence_code="RED_LIGHT")
        run(e, "contest_challan", "2026-03-01", challan_id="C")
        self.assertEqual(e.challan_state(e.challans["C"], datetime(2026, 4, 1))["status"], "ISSUED")
        self.assertEqual(e.challan_state(e.challans["C"], datetime(2026, 4, 2))["status"], "ESCALATED")
        run(e, "decide_challan", "2026-04-02", challan_id="C", decision="UPHOLD")
        self.assertEqual(e.challan_state(e.challans["C"], datetime(2026, 5, 2))["status"], "COURT_REFERRED")

    def test_br26_camera_owner_fallback_and_nomination_deadline(self):
        e = Engine(CONFIG)
        e.execute(vehicle())
        run(e, "issue_challan", "2026-01-01", challan_id="C", vehicle_id="V", offence_code="RED_LIGHT", evidence="CAMERA")
        self.assertEqual(run(e, "licence_report", "2026-01-16", licence="DL-OWNER")["points"], 0)
        self.assertEqual(run(e, "licence_report", "2026-01-17", licence="DL-OWNER")["points"], 3)
        with self.assertRaises(RuleError):
            run(e, "nominate_driver", "2026-01-17", challan_id="C", driver_licence="DL-LATE")
        other = Engine(CONFIG)
        other.execute(vehicle())
        run(other, "issue_challan", "2026-01-01", challan_id="C", vehicle_id="V", offence_code="RED_LIGHT", evidence="CAMERA")
        run(other, "nominate_driver", "2026-01-16", challan_id="C", driver_licence="DL-NOM")
        self.assertEqual(run(other, "licence_report", "2026-01-17", licence="DL-NOM")["points"], 3)
        self.assertEqual(run(other, "licence_report", "2026-01-17", licence="DL-OWNER")["points"], 0)

    def test_br29_puc_document_waiver_and_invalid_proof(self):
        e = Engine(CONFIG)
        e.execute(vehicle())
        run(e, "issue_challan", "2026-01-02", challan_id="P", vehicle_id="V", offence_code="EXPIRED_PUC")
        with self.assertRaises(RuleError):
            run(e, "produce_document", "2026-01-16", challan_id="P", document_type="puc", valid_from="2026-01-03", valid_until="2026-02-01")
        self.assertEqual(run(e, "produce_document", "2026-01-17", challan_id="P", document_type="puc", valid_from="2026-01-01", valid_until="2026-02-01")["status"], "WAIVED")

    def test_br30_br32_insurance_gate_and_payment_reconciliation(self):
        e = Engine(CONFIG)
        e.execute(vehicle(insurance_until="2026-01-01"))
        with self.assertRaises(RuleError):
            run(e, "transfer", "2026-01-02", vehicle_id="V", sale_date="2026-01-01", new_owner="Buyer")
        run(e, "update_documents", "2026-01-02", vehicle_id="V", insurance_until="2027-01-01")
        run(e, "issue_challan", "2026-01-02", challan_id="A", vehicle_id="V", offence_code="RED_LIGHT")
        run(e, "issue_challan", "2026-01-02", challan_id="B", vehicle_id="V", offence_code="SPEEDING")
        with self.assertRaises(RuleError):
            run(e, "pay_challan", "2026-01-03", challan_id="A", amount=999, payment_ref="REF")
        self.assertEqual(run(e, "pay_challan", "2026-01-03", challan_id="A", amount=1000, payment_ref="REF")["status"], "PAID")
        with self.assertRaises(RuleError):
            run(e, "pay_challan", "2026-01-03", challan_id="B", amount=1000, payment_ref="REF")
        self.assertEqual(run(e, "pay_challan", "2026-01-03", challan_id="B", amount=1000, payment_ref="REF2")["status"], "PAID")

    def test_br30_transport_tax_gate_and_atomic_document_update(self):
        e = Engine(CONFIG)
        e.execute(vehicle("T", "LMV_TRANSPORT", insurance_until="2026-01-01"))
        with self.assertRaises(RuleError):
            run(e, "pay_transport_tax", "2026-01-02", vehicle_id="T", quarter_start="2026-01-01")
        with self.assertRaises(ValueError):
            run(e, "update_documents", "2026-01-02", vehicle_id="T", insurance_until="not-a-date")
        self.assertEqual(e.vehicles["T"]["insurance_until"], "2026-01-01")
        run(e, "update_documents", "2026-01-02", vehicle_id="T", insurance_until="2027-01-01")
        self.assertEqual(run(e, "pay_transport_tax", "2026-01-02", vehicle_id="T", quarter_start="2026-01-01")["late_fee"], 30)


if __name__ == "__main__":
    unittest.main()
