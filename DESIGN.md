# Design and business-rule register

## Domain model

`Engine` owns vehicles, challans, issued marks, payment references, ordered series, and offence rules. A vehicle contains identity, owner, registration state, tax charges, document validity, fitness and permit records, NOC, hypothecation, transfer history, and migration history. A challan contains offence, time, base amount, repeat flag, evidence, licence assignment, contest, resolution, payment, and status history. Services reject invalid transitions through `RuleError`. Reports compute time-driven statuses for the requested date.

```mermaid
classDiagram
  Engine "1" --> "many" Vehicle
  Engine "1" --> "many" Challan
  Vehicle "1" --> "many" TaxCharge
  Vehicle "1" --> "many" FitnessRecord
  Vehicle "1" --> "many" PermitRecord
  Vehicle "1" --> "many" Transfer
  Vehicle "1" --> "many" Migration
  Challan --> OffenceRule
  Challan --> Licence
```

```mermaid
stateDiagram-v2
  [*] --> ISSUED
  ISSUED --> PAID: exact payment through day 60
  ISSUED --> ESCALATED: day 61, plus contest freeze
  ESCALATED --> PAID: reconciled payment
  ESCALATED --> COURT_REFERRED: day 91, plus contest freeze
  ISSUED --> DISMISSED: contest decision
  ESCALATED --> DISMISSED: contest decision
  ISSUED --> WAIVED: timely valid document
  COURT_REFERRED --> PAID: court resolution
  COURT_REFERRED --> DISMISSED: court resolution
```

## Rule register

| ID | Rule |
| --- | --- |
| BR-01 | Register the six allowed classes with price excluding GST and required vehicle, owner, state, and document fields. |
| BR-02 | Private 2W lifetime road-tax slabs: 10% through Rs 50,000; 12% through Rs 1 lakh; 18% above. |
| BR-03 | LMV private lifetime slabs: 13% through Rs 5 lakh; 14% through Rs 10 lakh; 17% through Rs 20 lakh; 18% above. |
| BR-04 | EV road tax is 0% before sunset date and 5% on/after it. EVs owe no cess. |
| BR-05 | Diesel private LMV cess is 2% of price; luxury cess is 1% only above Rs 20 lakh. |
| BR-06 | Private vehicles older than 15 years pay green tax on 5-year renewal: Rs 1,000 for 2W, Rs 5,000 otherwise. |
| BR-07 | Transport quarterly tax is annual class rate divided by four, rounded up to Rs 10. |
| BR-08 | Late quarterly tax adds 2% per month or part, capped at 20%; two unpaid quarters block fitness. |
| BR-09 | Sequential marks span 0001–9999; fancy numbers are skipped; rollover advances series. |
| BR-10 | Fancy marks require an auction bid meeting tier reserve of Rs 1 lakh, Rs 50,000, or Rs 25,000. |
| BR-11 | Temporary registration is valid 30 days, then vehicle is NON_COMPLIANT until a permanent mark. |
| BR-12 | New transport fitness lasts two years, later renewal one year; private fitness begins at 15 years, then five-year periods. |
| BR-13 | Fitness renewal may begin 60 days before expiry; an on-time renewal keeps the expiry anniversary. |
| BR-14 | One re-test within 15 days of failed inspection is free; late renewal costs Rs 50/day, capped at Rs 5,000, and runs from inspection date. |
| BR-15 | Transport permits are CONTRACT/STAGE/GOODS for five years, with annual authorisation. |
| BR-16 | Permit issue/renewal requires fitness, insurance, paid tax; a lapse over six months requires a fresh application at twice renewal fee. |
| BR-17 | Transfer requires no hypothecation and pending challans of at most Rs 2,000. |
| BR-18 | Transfer fee is Rs 150 for 2W, Rs 500 otherwise; after 30 days from sale, add Rs 300 per month or part. |
| BR-19 | Financier NOC precedes hypothecation termination. |
| BR-20 | Inter-state NOC needs paid tax and no pending challans. |
| BR-21 | New-state lifetime tax uses price depreciated 7% per completed year, capped at 70%. |
| BR-22 | Old-state unused lifetime tax is refunded pro-rata over 15 years, rounded down, only after NOC utilisation confirmation within 12 months. |
| BR-23 | Fine master sets offence amounts; a repeat within 12 months doubles fine up to Rs 10,000 except fixed repeat amounts. Dismissed offences do not count. |
| BR-24 | Challans move from ISSUED to ESCALATED on day 61 with 50% surcharge, then COURT_REFERRED on day 91; court referral blocks RTO services. |
| BR-25 | Contest freezes the clock for up to 30 days pending decision. |
| BR-26 | Identified-driver points apply to licence; unidentified camera points go to owner after a 15-day nomination period. |
| BR-27 | Twelve points in a rolling 24 months suspend a licence six months; a second suspension within five years revokes it. |
| BR-28 | Helmet offence disqualifies licence for three months; drunk driving refers directly to court. |
| BR-29 | Valid insurance or PUC dated on/before offence, produced within 15 days, waives the matching challan. |
| BR-30 | RTO services require insurance valid on application date and PUC valid for the next 30 days. |
| BR-31 | Dossier, daily registration register, challan ageing, and licence reports expose computed state for a date. |
| BR-32 | Payment requires exact due amount and a globally unique reference. |

## Module ownership for the PDF

The team must assign named owners in its PDF before submission. Suggested split for the three enrolled members: (1) `rules.py` tax and date calculations, (2) `engine.py` vehicle, fitness, permit, transfer, migration, (3) `engine.py` challans, licence, reporting plus `__main__.py`. Since the user is implementing the software alone, this is a planning suggestion and does not claim that other members authored code.
