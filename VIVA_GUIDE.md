# Viva preparation and live-change guide

The panel may ask each member to explain and modify their own module. Harshdeep has implemented the current code. Laya and Aanon have assigned areas for review and explanation, but the assignment explicitly expects genuine individual commits and live code changes. Each person should practise on their area and commit their own work before the viva.

The [current screen recording](https://drive.google.com/file/d/1d_bc8Imf5juSVkK1Osfs4VpRQA9UALEv/view?usp=drivesdk) provides a walkthrough of the main flow and two date boundaries. It runs 3:42.9, so replace it with a genuine approximately five-minute recording for final submission.

## Core explanations

**Tax slab and cess order:** Read `rto/rules.py::road_tax` and `cesses`. Choose the percentage from class and price band, multiply by ex-showroom price excluding GST, then calculate diesel/luxury/green charges separately on price. A Rs 5 lakh private LMV uses 13%, giving Rs 65,000; a price above Rs 20 lakh triggers luxury cess. EVs have no cess and use 0% before, 5% on/after the sunset date.

**Challan clock:** Read `rto/engine.py::challan_state` and `_pause`. The issued date is day 0. Through day 60 at 23:59 the original amount is payable. At day 61, add 50%; at day 91, status becomes COURT_REFERRED and RTO services are blocked. Contest freezes at most 30 elapsed days or until an earlier decision. A later decision cannot lengthen that freeze.

**Rolling points:** Read `rto/engine.py::licence_report`. Driver points are assigned on offence; an unidentified CAMERA offence goes to the owner only after the 15-day nomination window. For a report date, sum eligible points from the previous 24 calendar months inclusive. At 12 points, suspend six months; a second suspension within five years revokes the licence.

## Assigned explanation areas

| Person | Walkthrough focus | Live-change practice |
| --- | --- | --- |
| Harshdeep | Registration, tax, mark series, migration integration and all code architecture. | Change a tax threshold/rate in `rules.py`, update its test, run suite. |
| Laya | Fitness/permit windows, transfer checks and NOC/refund; explain diagrams and PDF. | With Harshdeep, make a genuine small service-rule or test edit, commit it and explain the result. |
| Aanon | Challan state machine, document waiver, points and reports; explain demo output. | With Harshdeep, make a genuine challan-rule or test edit, commit it and explain the result. |

## Questions to rehearse

1. Why does Rs 50,000 2W price use 10%, while Rs 50,001 uses 12% on the full price?
2. Why is an EV registered on the sunset date taxed at 5% but charged no cess?
3. What happens when a fancy number is next in the sequence and no auction has occurred?
4. Why does an on-time fitness application retain the expiry anniversary even if inspection happens later?
5. What is blocked by two unpaid transport-tax quarters? What if a permit lapses over six months?
6. How does a financier NOC affect transfer? How is old-state refund gated?
7. What happens at day 60 23:59, day 61 00:00, and day 91 for an unpaid challan?
8. What if the contest decision arrives after the 30-day freeze cap?
9. How are camera points assigned when no driver is nominated, and what happens when an old point leaves the 24-month window?
10. Which values were unspecified in the brief, and how will official sample outputs settle them?
