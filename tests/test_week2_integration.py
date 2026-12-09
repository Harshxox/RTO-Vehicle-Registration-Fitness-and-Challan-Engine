"""End-to-end Week 2 check through the same CLI used for submission."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class Week2IntegrationTests(unittest.TestCase):
    def test_full_command_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "results.json"
            subprocess.run(
                [sys.executable, "-m", "rto", "--config", "examples/config.json",
                 "--commands", "examples/week2_commands.jsonl", "--output", str(output)],
                cwd=ROOT, check=True, capture_output=True, text=True,
            )
            rows = json.loads(output.read_text(encoding="utf-8"))

        self.assertEqual(len(rows), 42)
        registrations = {r["result"]["vehicle_id"]: r["result"] for r in rows if r["action"] == "register"}
        self.assertEqual(registrations["CAR-01"]["charges"]["road_tax"], 65_000)
        self.assertEqual(registrations["BIKE-01"]["charges"]["road_tax"], 5_000)
        self.assertEqual(registrations["TAXI-01"]["fitness_until"], "2028-01-01")

        def first(action):
            return next(r["result"] for r in rows if r["action"] == action)

        self.assertEqual(first("auction")["mark"], "KA0002")
        self.assertEqual(first("permanent_registration")["mark"], "KA0005")
        self.assertEqual(first("permit")["valid_until"], "2031-01-01")
        self.assertEqual((first("transfer")["fee"], first("transfer")["late_fee"]), (500, 0))
        migration = first("migrate")
        self.assertEqual((migration["depreciated_price"], migration["road_tax"]), (300_000, 39_000))
        self.assertEqual((migration["previous_mark"], migration["new_mark"]), ("KA0001", "KA0006"))
        self.assertEqual(first("confirm_noc_utilisation")["refund"], 45_866)

        fitness = [r["result"] for r in rows if r["action"] == "fitness_inspection"]
        self.assertEqual([f["result"] for f in fitness], ["FAIL", "PASS"])
        self.assertTrue(fitness[1]["free_retest"])
        self.assertEqual(fitness[1]["fitness_until"], "2029-01-01")
        self.assertEqual([r["result"]["late_fee"] for r in rows if r["action"] == "pay_transport_tax"], [0] * 9)

        dossiers = {r["result"]["vehicle_id"]: r["result"] for r in rows if r["action"] == "dossier"}
        self.assertEqual(dossiers["TAXI-01"]["unpaid_quarters"], [])
        self.assertEqual(dossiers["TAXI-01"]["permit"]["authorisation_until"], "2029-01-01")
        self.assertEqual((dossiers["MIG-01"]["mark"], dossiers["MIG-01"]["state"]), ("KA0006", "TN"))
        self.assertEqual(first("registration_register")["count"], 4)
        ageing = {c["challan_id"]: c["status"] for c in first("challan_ageing")["challans"]}
        self.assertEqual(ageing, {"CH-001": "PAID", "CH-002": "WAIVED", "CH-003": "PAID", "CH-004": "PAID"})
        self.assertEqual(first("licence_report")["points"], 3)

    def test_invalid_command_reports_line_and_writes_no_partial_output(self):
        valid = (ROOT / "examples" / "commands.jsonl").read_text(encoding="utf-8").splitlines()[0]
        with tempfile.TemporaryDirectory() as directory:
            command_file = Path(directory) / "invalid.jsonl"
            output = Path(directory) / "results.json"
            command_file.write_text(valid + "\n" + '{"action":"unknown","date":"2026-01-02"}' + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "rto", "--config", "examples/config.json",
                 "--commands", str(command_file), "--output", str(output)],
                cwd=ROOT, capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("command line 2", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
