"""Five-minute terminal walkthrough. Use --auto for a noninteractive smoke check."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rto import Engine  # noqa: E402


def section(title: str, *, automatic: bool) -> None:
    if not automatic:
        input("\nPress Enter for the next section...")
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def result(rows: list[dict], action: str, *, vehicle_id: str | None = None) -> dict:
    for row in rows:
        if row["action"] == action and (vehicle_id is None or row["result"].get("vehicle_id") == vehicle_id):
            return row["result"]
    raise RuntimeError(f"missing demo result: {action} {vehicle_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description="PS-077 guided demo")
    parser.add_argument("--auto", action="store_true", help="run without Enter prompts")
    args = parser.parse_args()

    print("AI-024 / PS-077 - RTO back-end engine")
    print("Python 3.10+ | JSONL command file | no UI or external packages")
    print("Synthetic data: the official Week 2 sample has not been supplied.")
    section("1. Run the full command file", automatic=args.auto)
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "results.json"
        command = [sys.executable, "-m", "rto", "--config", "examples/config.json",
                   "--commands", "examples/week2_commands.jsonl", "--output", str(output)]
        print("$ python -m rto --config examples/config.json --commands examples/week2_commands.jsonl --output results.json")
        subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
        rows = json.loads(output.read_text(encoding="utf-8"))
        print(f"Processed {len(rows)} commands successfully.")

    section("2. Registration, taxes and marks", automatic=args.auto)
    registrations = {r["result"]["vehicle_id"]: r["result"] for r in rows if r["action"] == "register"}
    for key in ("CAR-01", "BIKE-01", "TAXI-01"):
        item = registrations[key]
        print(f"{key}: road tax Rs {item['charges']['road_tax']:,}; initial mark {item['mark']}")
    print("Fancy auction:", result(rows, "auction"))
    print("Permanent mark for temporary bike:", result(rows, "permanent_registration"))

    section("3. Fitness, permit, transfer and migration", automatic=args.auto)
    taxi = result(rows, "dossier", vehicle_id="TAXI-01")
    migration = result(rows, "migrate")
    print("Transport tax: nine paid quarters; unpaid:", taxi["unpaid_quarters"])
    print("Fitness after failed inspection and free re-test: valid until", taxi["fitness_until"])
    print("Permit: valid until", taxi["permit"]["until"], "; annual authorisation until", taxi["permit"]["authorisation_until"])
    print("Ownership transfer:", result(rows, "transfer"))
    print("Migration: Rs", migration["road_tax"], "road tax on Rs", migration["depreciated_price"],
          "; new mark", migration["new_mark"])
    print("Old-state refund: Rs", result(rows, "confirm_noc_utilisation")["refund"])

    section("4. Challans, licence points and reports", automatic=args.auto)
    ageing = result(rows, "challan_ageing")
    print("Challan states:", {r["challan_id"]: r["status"] for r in ageing["challans"]})
    print("Daily register count:", result(rows, "registration_register")["count"])
    print("Nominated driver points:", result(rows, "licence_report")["points"])

    section("5. Edge case A - EV sunset boundary", automatic=args.auto)
    edge = Engine({"ev_sunset_date": "2026-06-01", "series": ["EV"]})
    def ev(key: str, when: str) -> dict:
        return {"action": "register", "date": when, "vehicle_id": key, "class": "EV",
                "ex_showroom_price": 1_000_000, "gst": 180_000, "fuel": "ELECTRIC",
                "power_kw": 80, "seats": 5, "laden_tonnes": 1.5,
                "manufacture_date": "2026-01-01", "owner": "Demo Owner", "state": "KA",
                "insurance_until": "2028-01-01", "puc_until": "2028-01-01"}
    before = edge.execute(ev("EV-BEFORE", "2026-05-31"))["result"]["charges"]
    on_date = edge.execute(ev("EV-ON", "2026-06-01"))["result"]["charges"]
    print("31 May: road tax Rs", before["road_tax"], "; cess", before["cess"])
    print("1 June sunset date: road tax Rs", on_date["road_tax"], "; cess", on_date["cess"])

    section("6. Edge case B - challan at day 60 versus day 61", automatic=args.auto)
    clock = Engine({"series": ["KA"]})
    clock.execute({"action": "register", "date": "2026-01-01", "vehicle_id": "CLOCK",
                   "class": "LMV_PRIVATE", "ex_showroom_price": 500_000, "gst": 90_000,
                   "fuel": "PETROL", "engine_cc": 1200, "seats": 5, "laden_tonnes": 1.5,
                   "manufacture_date": "2025-01-01", "owner": "Demo Owner", "state": "KA",
                   "insurance_until": "2028-01-01", "puc_until": "2028-01-01"})
    for key, code in (("DAY60", "RED_LIGHT"), ("DAY61", "SPEEDING")):
        clock.execute({"action": "issue_challan", "date": "2026-01-01", "challan_id": key,
                       "vehicle_id": "CLOCK", "offence_code": code})
    day60 = clock.execute({"action": "pay_challan", "date": "2026-03-02T23:59:00",
                           "challan_id": "DAY60", "amount": 1000, "payment_ref": "EDGE60"})["result"]
    day61 = clock.execute({"action": "pay_challan", "date": "2026-03-03T00:00:00",
                           "challan_id": "DAY61", "amount": 1500, "payment_ref": "EDGE61"})["result"]
    print("Day 60 at 23:59: Rs", day60["reconciled_amount"])
    print("Day 61 at 00:00: Rs", day61["reconciled_amount"], "(50% escalation)")
    print("\nDemo complete. The rule-to-test matrix and 38 tests provide deeper evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
