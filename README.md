# AI-024 · PS-077 RTO Engine

Python 3.10+ command-file implementation of vehicle registration, taxes, fitness, permits, transfer, migration, challans, licence points, and reports. The program uses only the Python standard library; pytest is an optional test dependency. There is no UI or server.

## Run

From this directory:

```bash
python -m rto --config examples/config.json --commands examples/commands.jsonl --output results.json
python -m rto --config examples/config.json --commands examples/week2_commands.jsonl --output week2-results.json
python -m unittest discover -s tests -v
python demo/run_demo.py
```

For the submission's pytest command, install the test dependency once with `python -m pip install -r requirements-dev.txt`, then run all tests with **`python -m pytest -q`**.

The output is a JSON array with one result per command. The short example writes nine results; the [Week 2 synthetic scenario](examples/week2_commands.jsonl) runs 42 commands across the core flows, with [checked-in results](examples/week2_results.json). The [Week 2 checkpoint record](WEEK2_CHECKPOINT.md) distinguishes verified local work from the external sharing and team commits still needed. The CLI stops at the first invalid command and gives its file line number. Commands execute in chronological order; dates may repeat. An ISO date means midnight, and an ISO timestamp provides minute or second precision.

The [Week 3 checkpoint](WEEK3_CHECKPOINT.md) and [rule-to-test matrix](RULE_TEST_MATRIX.md) record validation and a test for every BR-01 to BR-32 rule. The [guided Week 4 demo](demo/DEMO_SCRIPT.md) runs the main flow and two edge cases; use `python demo/run_demo.py --auto` for an unattended check. Harshdeep is the sole current software implementer; the [team handoff](TEAM_TASKS.md) assigns Laya and Aanon review, documentation and viva areas without attributing code to them.

## Files and input contract

`config.json` contains `ev_sunset_date`, ordered two-letter `series`, optional `series_start_number`, `fancy_numbers` (`number`, `tier` 1–3), fee amounts, and an optional `offence_master`. Fancy numbers are reserved in every series and skipped by sequential allocation. After 9999 the next listed series begins; when the list ends, the two-letter code advances alphabetically. Registration fees, fitness fee, and permit fees are configurable because the brief does not set amounts. The example config makes those choices explicit.

Inter-state re-registration issues the next available mark from the configured active series and retains the prior mark in the dossier. The brief does not provide a separate series mapping for each state; the series input is treated as a shared allocation pool until official sample files clarify it.

`commands.jsonl` contains one JSON object per line. Every object has `action` and `date`. Blank lines and lines starting with `#` are ignored. A `vehicle_id` identifies a vehicle; a `challan_id` identifies a challan. There is no CSV adapter yet because the Week 2 sample file layouts have not been supplied. The provided JSON format can represent the full sample volume.

### Actions

| Action | Additional fields |
| --- | --- |
| `register` | `vehicle_id`, `class`, `ex_showroom_price`, `gst`, `fuel`, `engine_cc` or `power_kw`, `seats`, `laden_tonnes`, `manufacture_date`, `owner`, optional `owner_licence`, `state`, `insurance_until`, `puc_until`, optional `temporary` |
| `permanent_registration` | `vehicle_id` |
| `auction` | `vehicle_id`, `number`, `winning_bid`, optional `series` |
| `update_documents` | `vehicle_id`, `insurance_until` and/or `puc_until` |
| `pay_transport_tax` | `vehicle_id`, `quarter_start` (Jan/Apr/Jul/Oct 1) |
| `fitness_inspection` | `vehicle_id`, `result`: `PASS` or `FAIL`, optional `application_date` (defaults to inspection command date) |
| `permit` | `vehicle_id`, `permit_type`: `CONTRACT`, `STAGE`, `GOODS` |
| `permit_authorisation` | `vehicle_id` |
| `add_hypothecation` | `vehicle_id`, `financier` |
| `financier_noc` | `vehicle_id`, `financier` |
| `terminate_hypothecation` | `vehicle_id` |
| `transfer` | `vehicle_id`, `sale_date`, `new_owner`, optional `new_owner_licence` |
| `issue_noc` | `vehicle_id`, `new_state` |
| `migrate` | `vehicle_id`, `new_state` |
| `confirm_noc_utilisation` | `vehicle_id` |
| `issue_challan` | `challan_id`, `vehicle_id`, `offence_code`, optional `driver_licence`, optional `evidence`: `OFFICER` or `CAMERA` |
| `contest_challan` | `challan_id` |
| `decide_challan` | `challan_id`, `decision`: `UPHOLD` or `DISMISS` |
| `nominate_driver` | `challan_id`, `driver_licence` |
| `produce_document` | `challan_id`, `document_type`: `insurance` or `puc`, `valid_from`, `valid_until` |
| `pay_challan` | `challan_id`, exact `amount`, unique `payment_ref` |
| `court_resolve` | `challan_id`, `disposition`: `PAID` or `DISMISSED`; for `PAID`, `amount` and unique `payment_ref` |
| `dossier` | `vehicle_id` |
| `registration_register` | optional `report_date` |
| `challan_ageing` | optional `report_date` |
| `licence_report` | `licence` |

The default offence master has `NO_HELMET`, `SPEEDING`, `RED_LIGHT`, `NO_INSURANCE`, `DRUNK_DRIVING`, and `EXPIRED_PUC`. A supplied `offence_master` replaces that default in full, so the 12-code evaluation master can be used exactly as provided. Each code needs `amount` and `points`; it may also define `amount_lmv`, `amount_other`, `repeat_amount`, `court`, `disqualification_months`, and `document_waiver`. `NO_INSURANCE` uses a fixed Rs 4,000 repeat amount in the default master. The brief does not specify the expired-PUC fine, so the example default is Rs 1,000; replace it with the supplied master when available.

## Rule interpretation and gaps

The [final design PDF](Final_Design_AI-024_PS-077.pdf) is the Week 4 design deliverable. Its editable [Word source](Design_Document_AI-024_PS-077_Rule_Register_and_Ownership.docx) and the [rule register and design](DESIGN.md) are included. The [Week 1 design PDF](Week1_Design_AI-024_PS-077.pdf) preserves the original checkpoint. [Team tasks](TEAM_TASKS.md) names each member's assigned area and weekly deliverables. The [decision log](DECISIONS.md) records implementation choices. Amounts are integer rupees. Percentage charges use decimal arithmetic and half-up rupee rounding; the specified refund uses floor rounding. A quarter is a calendar quarter. Late transport tax is 2% for each month or part thereof from its due date, capped at 20%. First-quarter tax is due on registration day when registration happens after the quarter starts. A challan remains payable without surcharge through day 60 at 23:59; escalation starts day 61 at 00:00, and court referral starts day 91 at 00:00, shifted by any contest freeze. A contested challan freezes up to 30 days or until decision, whichever is earlier.

The Week 2 sample and expected output files are absent from the supplied emails. Their exact file format, the complete 12-code offence master, fee schedule, and some unspecified rounding choices may require adjustment when released. The tests cover the explicit boundaries in the brief; they do not certify a match against those unseen expected outputs.

## Repository layout

`rto/rules.py` contains pure tax, date, depreciation, and fine calculations. `rto/engine.py` owns state and validates transitions. `rto/__main__.py` reads the command file. `tests/test_engine.py` is the single-command test suite. `examples/` is a small runnable scenario.

## Final submission and viva

The [Week 4 submission record](FINAL_SUBMISSION.md) lists the deliverables, verification and external steps still needed. The repository is published at [Harshxox/RTO-Vehicle-Registration-Fitness-and-Challan-Engine](https://github.com/Harshxox/RTO-Vehicle-Registration-Fitness-and-Challan-Engine). The [one-page project summary](PROJECT_SUMMARY.md) and [viva guide](VIVA_GUIDE.md) support the presentation. The [screen recording](https://drive.google.com/file/d/1d_bc8Imf5juSVkK1Osfs4VpRQA9UALEv/view?usp=drivesdk) shows the main flow and two edge cases, but runs 3:42.9; the assignment requires a five-minute recording. Replace it with a compliant recording before final submission. Replying on the assignment email thread and attending the viva remain pending. Teammate commits must reflect their own real edits.
