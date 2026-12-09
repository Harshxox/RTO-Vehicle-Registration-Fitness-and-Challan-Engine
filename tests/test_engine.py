import unittest
from datetime import date, timedelta

from rto import Engine, RuleError


CONFIG = {"ev_sunset_date": "2026-06-01", "series": ["KA", "KB"],
          "fancy_numbers": [{"number": 2, "tier": 1}], "fitness_fee": 500,
          "permit_fresh_fee": 2000, "permit_renewal_fee": 1000}


def vehicle(key="V1", kind="LMV_PRIVATE", price=500000, on="2026-01-01", **overrides):
    row = {"action": "register", "date": on, "vehicle_id": key, "class": kind,
           "ex_showroom_price": price, "gst": 90000, "fuel": "PETROL", "engine_cc": 1200,
           "seats": 4, "laden_tonnes": 4, "manufacture_date": "2025-01-01",
           "owner": "Owner", "owner_licence": "DL1", "state": "KA",
           "insurance_until": "2050-01-01", "puc_until": "2050-01-01"}
    row.update(overrides)
    return row


def cmd(action, on, **values):
    return {"action": action, "date": on, **values}


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.e = Engine(CONFIG)

    def run_cmd(self, command):
        return self.e.execute(command)["result"]

    def test_tax_boundaries_ev_sunset_and_cess(self):
        a = self.run_cmd(vehicle("A", "2W", 50000))["charges"]
        b = self.run_cmd(vehicle("B", "LMV_PRIVATE", 500000))["charges"]
        c = self.run_cmd(vehicle("C", "LMV_PRIVATE", 2000000, fuel="DIESEL"))["charges"]
        d = self.run_cmd(vehicle("D", "LMV_PRIVATE", 2000001))["charges"]
        self.assertEqual((a["road_tax"], b["road_tax"], c["road_tax"]), (5000, 65000, 340000))
        self.assertEqual(c["cess"], {"diesel": 40000, "luxury": 0, "green": 0})
        self.assertEqual(d["cess"]["luxury"], 20000)
        self.assertEqual(self.run_cmd(vehicle("E", "EV", 1000000, on="2026-05-31"))["charges"]["road_tax"], 0)
        self.assertEqual(self.run_cmd(vehicle("F", "EV", 1000000, on="2026-06-01"))["charges"]["road_tax"], 50000)

    def test_fancy_skip_auction_and_temporary_expiry(self):
        self.assertEqual(self.run_cmd(vehicle("A"))["mark"], "KA0001")
        self.assertEqual(self.run_cmd(vehicle("B"))["mark"], "KA0003")
        self.run_cmd(vehicle("C", temporary=True))
        self.assertEqual(self.run_cmd(cmd("dossier", "2026-02-01", vehicle_id="C"))["status"], "NON_COMPLIANT")
        with self.assertRaises(RuleError):
            self.run_cmd(cmd("auction", "2026-02-02", vehicle_id="C", number=2, winning_bid=99999))
        self.assertEqual(self.run_cmd(cmd("auction", "2026-02-02", vehicle_id="C", number=2, winning_bid=100000))["mark"], "KA0002")

    def test_quarterly_tax_late_and_fitness_block(self):
        self.run_cmd(vehicle("T", "LMV_TRANSPORT"))
        with self.assertRaises(RuleError):
            self.run_cmd(cmd("fitness_inspection", "2026-04-01", vehicle_id="T", result="PASS"))
        tax = self.run_cmd(cmd("pay_transport_tax", "2026-04-01", vehicle_id="T", quarter_start="2026-01-01"))
        self.assertEqual((tax["base"], tax["late_fee"]), (1500, 90))
        self.run_cmd(cmd("pay_transport_tax", "2026-04-01", vehicle_id="T", quarter_start="2026-04-01"))
        with self.assertRaises(RuleError):
            self.run_cmd(cmd("fitness_inspection", "2026-04-01", vehicle_id="T", result="PASS"))

    def test_fitness_boundary_retest_and_late_fee(self):
        self.run_cmd(vehicle("T", "LMV_TRANSPORT"))
        self.run_cmd(cmd("pay_transport_tax", "2026-01-01", vehicle_id="T", quarter_start="2026-01-01"))
        # Tax for each elapsed quarter is required before renewing.
        for y in (2026, 2027):
            for m in (1, 4, 7, 10):
                if y == 2026 and m == 1:
                    continue
                d = f"{y}-{m:02d}-01"
                self.run_cmd(cmd("pay_transport_tax", d, vehicle_id="T", quarter_start=d))
        self.assertEqual(self.run_cmd(cmd("fitness_inspection", "2027-11-02", vehicle_id="T", result="FAIL"))["result"], "FAIL")
        passed = self.run_cmd(cmd("fitness_inspection", "2027-11-17", vehicle_id="T", result="PASS"))
        self.assertTrue(passed["free_retest"])
        self.assertEqual(passed["fitness_until"], "2029-01-01")
        # Chronological commands are enforced; a separate engine tests one-day-late renewal.
        other = Engine(CONFIG)
        other.execute(vehicle("X", "LMV_TRANSPORT"))
        for y in (2026, 2027, 2028):
            for m in (1, 4, 7, 10):
                d = f"{y}-{m:02d}-01"
                if d > "2028-01-02":
                    break
                other.execute(cmd("pay_transport_tax", d, vehicle_id="X", quarter_start=d))
        result = other.execute(cmd("fitness_inspection", "2028-01-02", vehicle_id="X", result="PASS"))["result"]
        self.assertEqual((result["late_fee"], result["fitness_until"]), (50, "2029-01-02"))

    def test_permit_and_transfer_hypothecation(self):
        self.run_cmd(vehicle("T", "LMV_TRANSPORT"))
        self.run_cmd(cmd("pay_transport_tax", "2026-01-01", vehicle_id="T", quarter_start="2026-01-01"))
        p = self.run_cmd(cmd("permit", "2026-01-01", vehicle_id="T", permit_type="GOODS"))
        self.assertEqual((p["valid_until"], p["fee"]), ("2031-01-01", 2000))
        self.run_cmd(cmd("add_hypothecation", "2026-01-01", vehicle_id="T", financier="Bank"))
        with self.assertRaises(RuleError):
            self.run_cmd(cmd("transfer", "2026-01-31", vehicle_id="T", sale_date="2026-01-01", new_owner="Buyer"))
        self.run_cmd(cmd("financier_noc", "2026-01-31", vehicle_id="T", financier="Bank"))
        self.run_cmd(cmd("terminate_hypothecation", "2026-01-31", vehicle_id="T"))
        tr = self.run_cmd(cmd("transfer", "2026-01-31", vehicle_id="T", sale_date="2026-01-01", new_owner="Buyer"))
        self.assertEqual((tr["fee"], tr["late_fee"]), (500, 0))

    def test_migration_depreciation_and_refund(self):
        e = Engine({**CONFIG, "ev_sunset_date": "2050-01-01"})
        e.execute(vehicle("V", on="2016-01-01", manufacture_date="2015-01-01"))
        e.execute(cmd("issue_noc", "2026-01-01", vehicle_id="V", new_state="TN"))
        migration = e.execute(cmd("migrate", "2026-01-01", vehicle_id="V", new_state="TN"))["result"]
        self.assertEqual(migration["depreciated_price"], 150000)
        self.assertEqual(migration["road_tax"], 19500)
        self.assertNotEqual(migration["previous_mark"], migration["new_mark"])
        refund = e.execute(cmd("confirm_noc_utilisation", "2026-01-01", vehicle_id="V"))["result"]["refund"]
        self.assertGreater(refund, 0)
        self.assertLess(refund, 65000)

    def test_challan_day_60_61_contest_and_repeats(self):
        self.run_cmd(vehicle())
        issued = self.run_cmd(cmd("issue_challan", "2026-01-01T10:00:00", challan_id="C1", vehicle_id="V1", offence_code="SPEEDING", driver_licence="DL1"))
        self.assertEqual(issued["amount"], 1000)
        paid = self.run_cmd(cmd("pay_challan", "2026-03-02T23:59:00", challan_id="C1", amount=1000, payment_ref="P1"))
        self.assertEqual(paid["status"], "PAID")
        repeat = self.run_cmd(cmd("issue_challan", "2026-03-03", challan_id="C2", vehicle_id="V1", offence_code="SPEEDING"))
        self.assertEqual(repeat["amount"], 2000)
        state = self.e.challan_state(self.e.challans["C2"], __import__("datetime").datetime(2026, 5, 3))
        self.assertEqual((state["status"], state["amount_due"]), ("ESCALATED", 3000))
        self.run_cmd(cmd("contest_challan", "2026-05-03", challan_id="C2"))
        state = self.e.challan_state(self.e.challans["C2"], __import__("datetime").datetime(2026, 6, 2))
        self.assertEqual(state["status"], "ESCALATED")

    def test_camera_points_rolling_and_waiver(self):
        self.run_cmd(vehicle())
        for i, d in enumerate(("2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01"), 1):
            self.run_cmd(cmd("issue_challan", d, challan_id=f"S{i}", vehicle_id="V1", offence_code="SPEEDING", driver_licence="DL1"))
        report = self.run_cmd(cmd("licence_report", "2026-04-01", licence="DL1"))
        self.assertEqual((report["points"], report["status"]), (12, "SUSPENDED"))
        self.run_cmd(cmd("issue_challan", "2026-05-01", challan_id="CAM", vehicle_id="V1", offence_code="RED_LIGHT", evidence="CAMERA"))
        self.assertEqual(self.run_cmd(cmd("licence_report", "2026-05-16", licence="DL1"))["points"], 12)
        self.assertEqual(self.run_cmd(cmd("licence_report", "2026-05-17", licence="DL1"))["points"], 15)
        self.run_cmd(cmd("issue_challan", "2026-05-17", challan_id="DOC", vehicle_id="V1", offence_code="NO_INSURANCE"))
        waiver = self.run_cmd(cmd("produce_document", "2026-06-01", challan_id="DOC", document_type="insurance", valid_from="2026-01-01", valid_until="2027-01-01"))
        self.assertEqual(waiver["status"], "WAIVED")

    def test_court_block_and_reconciliation(self):
        self.run_cmd(vehicle())
        self.run_cmd(cmd("issue_challan", "2026-01-02", challan_id="D", vehicle_id="V1", offence_code="DRUNK_DRIVING"))
        with self.assertRaises(RuleError):
            self.run_cmd(cmd("transfer", "2026-01-03", vehicle_id="V1", sale_date="2026-01-02", new_owner="B"))
        self.run_cmd(cmd("court_resolve", "2026-01-03", challan_id="D", disposition="PAID", amount=10000, payment_ref="COURT1"))
        self.assertEqual(self.run_cmd(cmd("dossier", "2026-01-03", vehicle_id="V1"))["status"], "ACTIVE")

    def test_series_rollover(self):
        e = Engine({"series": ["KA"], "series_start_number": 9999})
        self.assertEqual(e.execute(vehicle("A"))["result"]["mark"], "KA9999")
        self.assertEqual(e.execute(vehicle("B"))["result"]["mark"], "KB0001")

    def test_points_rolling_window_and_second_suspension(self):
        self.run_cmd(vehicle())
        for i, month in enumerate((1, 2, 3, 4), 1):
            self.run_cmd(cmd("issue_challan", f"2026-{month:02d}-01", challan_id=f"A{i}", vehicle_id="V1", offence_code="SPEEDING", driver_licence="DL1"))
        self.assertEqual(self.run_cmd(cmd("licence_report", "2028-01-01", licence="DL1"))["points"], 12)
        self.assertEqual(self.run_cmd(cmd("licence_report", "2028-01-02", licence="DL1"))["points"], 9)
        for i, month in enumerate((5, 6, 7, 8), 1):
            self.run_cmd(cmd("issue_challan", f"2028-{month:02d}-01", challan_id=f"B{i}", vehicle_id="V1", offence_code="SPEEDING", driver_licence="DL1"))
        report = self.run_cmd(cmd("licence_report", "2028-08-01", licence="DL1"))
        self.assertEqual(report["status"], "REVOKED")
        self.assertEqual(len(report["suspensions"]), 2)

    def test_private_fitness_green_tax_and_late_cap(self):
        e = Engine(CONFIG)
        e.execute(vehicle("W", "2W", 50000, on="2010-01-01", manufacture_date="2009-01-01"))
        result = e.execute(cmd("fitness_inspection", "2025-01-01", vehicle_id="W", result="PASS"))["result"]
        self.assertEqual((result["fitness_until"], result["green_tax"]), ("2030-01-01", 1000))
        late = e.execute(cmd("fitness_inspection", "2030-06-01", vehicle_id="W", result="PASS"))["result"]
        self.assertEqual(late["late_fee"], 5000)

    def test_challan_history_and_document_deadline(self):
        self.run_cmd(vehicle())
        self.run_cmd(cmd("issue_challan", "2026-01-01", challan_id="S", vehicle_id="V1", offence_code="SPEEDING"))
        history = self.run_cmd(cmd("dossier", "2026-04-02", vehicle_id="V1"))["challans"][0]["history"]
        self.assertEqual([x["status"] for x in history], ["ISSUED", "ESCALATED", "COURT_REFERRED"])
        self.run_cmd(cmd("issue_challan", "2026-04-02", challan_id="I", vehicle_id="V1", offence_code="NO_INSURANCE"))
        with self.assertRaises(RuleError):
            self.run_cmd(cmd("produce_document", "2026-04-18", challan_id="I", document_type="insurance", valid_from="2026-01-01", valid_until="2026-12-01"))

    def test_repeat_insurance_fine_and_helmet_disqualification(self):
        self.run_cmd(vehicle())
        first = self.run_cmd(cmd("issue_challan", "2026-01-02", challan_id="I1", vehicle_id="V1", offence_code="NO_INSURANCE"))
        second = self.run_cmd(cmd("issue_challan", "2026-01-03", challan_id="I2", vehicle_id="V1", offence_code="NO_INSURANCE"))
        self.assertEqual((first["amount"], second["amount"]), (2000, 4000))
        self.run_cmd(cmd("issue_challan", "2026-01-03", challan_id="H", vehicle_id="V1", offence_code="NO_HELMET", driver_licence="DL1"))
        self.assertEqual(self.run_cmd(cmd("licence_report", "2026-01-03", licence="DL1"))["status"], "DISQUALIFIED")

    def test_transfer_day_31_and_past_dossier(self):
        self.run_cmd(vehicle())
        entry = self.run_cmd(cmd("transfer", "2026-02-01", vehicle_id="V1", sale_date="2026-01-01", new_owner="Buyer"))
        self.assertEqual(entry["late_fee"], 300)
        self.assertEqual(self.e.dossier({"vehicle_id": "V1"}, __import__("datetime").datetime(2026, 1, 31))["owner"], "Owner")

    def test_transport_late_fee_cap_and_puc_service_gate(self):
        e = Engine(CONFIG)
        e.execute(vehicle("T", "LMV_TRANSPORT", puc_until="2026-02-01"))
        with self.assertRaises(RuleError):
            e.execute(cmd("permit", "2026-01-03", vehicle_id="T", permit_type="GOODS"))
        e.execute(cmd("update_documents", "2026-01-03", vehicle_id="T", puc_until="2050-01-01"))
        charge = e.execute(cmd("pay_transport_tax", "2027-01-01", vehicle_id="T", quarter_start="2026-01-01"))["result"]
        self.assertEqual(charge["late_fee"], 300)


if __name__ == "__main__":
    unittest.main()
