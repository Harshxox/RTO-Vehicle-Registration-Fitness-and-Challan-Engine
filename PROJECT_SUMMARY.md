# One-page project summary

**AI-024 / PS-077 - RTO Vehicle Registration, Fitness and Challan Engine**

**Implementation:** Python 3.10+ standard library, JSONL command file, JSON output, no UI.

**Current software implementer:** Harshdeep Sharma. Laya Shaju reviews and documents vehicle-service rules; Aanon Thomas Lino reviews and documents challan, licence and report rules.

## Problem and solution

An RTO must apply tax, validity and enforcement rules consistently across vehicle registration and later services. This engine processes dated commands in order and reports the resulting vehicle and challan state for any requested date. It uses `Decimal` for percentage charges and explicit date arithmetic for renewal windows, escalation, depreciation and rolling licence points.

## Main flows

Registration computes fees, road tax and cesses from ex-showroom price excluding GST, then issues a sequential mark or holds a fancy number for auction. Transport vehicles pay quarterly tax and maintain fitness and permits. Transfers require challan and hypothecation clearance. Inter-state migration requires an NOC, computes tax on depreciated price, issues a new mark and refunds unused old-state tax only after timely confirmation. Challans support payment, document waiver, contest, escalation, court referral and licence points.

## Evidence

The repository includes a 42-command synthetic end-to-end scenario, checked-in output, 38 automated tests and a rule-to-test matrix for BR-01 to BR-32. A scale check processed 400 vehicles, 150 fancy numbers and 900 challans. Run the suite with `python -m unittest discover -s tests -v`. The [current demo recording](https://drive.google.com/file/d/1d_bc8Imf5juSVkK1Osfs4VpRQA9UALEv/view?usp=drivesdk) is 3:42.9; a five-minute version is still needed for submission.

## Key design choices and limits

Tax slabs apply one percentage to the whole ex-showroom price. Cesses are calculated separately on price. A challan is payable at base fine through day 60 at 23:59; day 61 adds 50%, day 91 refers to court, and a contest pauses the clock for at most 30 days. Licence points use a rolling 24-month window. The official sample files, complete 12-code offence master and visible expected outputs have not arrived; configurable fee defaults and synthetic examples must be reconciled when they do. The repository is published at https://github.com/Harshxox/RTO-Vehicle-Registration-Fitness-and-Challan-Engine; sharing it on the assignment thread is still pending.
