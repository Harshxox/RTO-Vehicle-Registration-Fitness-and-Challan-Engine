# Final design - AI-024 / PS-077

**Project:** RTO Vehicle Registration, Fitness and Challan Engine
**Team:** Harshdeep Sharma (2460370), Laya Shaju (2460397), Aanon Thomas Lino (2462001)
**Language:** Python 3.10+
**Interface:** chronological JSONL command file; no user interface
**Status:** Local implementation and synthetic verification complete; official sample reconciliation, team review and mentor approval pending

## Problem and scope

The engine accepts vehicle, series, fancy-number, offence-master and application/challan information. It calculates registration charges and ongoing transport tax, allocates marks, maintains fitness and permits, processes transfer and migration, and manages challan and licence consequences. It emits deterministic JSON results and date-based reports. The primary design goal is rule correctness at thresholds and dates.

The four principal workflows are: (1) register and collect initial tax, (2) keep vehicle documents, transport tax, fitness and permit current, (3) transfer or migrate only after clearance checks, and (4) issue, resolve and report challans while applying licence consequences.

## Glossary

| Term | Meaning in this project |
| --- | --- |
| Ex-showroom price | Vehicle price before separately shown GST; the basis for percentage taxes and cesses. |
| Lifetime road tax | One-time private-vehicle tax computed from class and price, charged again on depreciated price at inter-state re-registration. |
| Green cess/tax | Diesel/luxury additions at registration or an age-based charge on private renewal. Never charged to an EV. |
| Quarterly tax | Calendar-quarter transport tax due at quarter start; overdue amounts incur capped monthly-part late fee. |
| Registration mark | Two-letter active series followed by 0001-9999. Fancy numbers require auction. |
| Temporary registration | Interim record valid 30 days; missing permanent mark after expiry means NON_COMPLIANT. |
| Fitness certificate | Inspection-backed validity for transport vehicles and older private vehicles. |
| Permit | CONTRACT, STAGE or GOODS transport permission valid five years with annual authorisation. |
| Hypothecation | Financier's recorded interest that blocks ownership transfer until financier NOC and termination. |
| NOC | No-objection certificate allowing inter-state migration; utilisation confirmation gates old-state tax refund. |
| Challan | Traffic-offence charge with offence master, payment, contest, escalation and court lifecycle. |
| Compounding | Settlement of a payable challan for its computed amount before court resolution is required. |
| Evidence flag | OFFICER or CAMERA; an unidentified CAMERA offence can eventually assign points to the owner's licence. |
| Licence points | Offence points counted in a rolling 24-month window for suspension/revocation. |
| PUC | Pollution-under-control certificate; RTO services need at least 30 more valid days. |
| Application date | Date an RTO service is requested; used for eligibility and late-fee calculation. |

## Inputs, outputs and validation

Configuration contains sunset date, ordered series, fancy tiers, fee schedule and offence master. The command file contains one dated JSON command per line. `register` records vehicle attributes; subsequent commands operate by immutable vehicle/challan IDs. Commands must be chronological. Invalid IDs, dates, classes, states, documents, duplicate marks or payments, and illegal state transitions produce a clear rule error; an invalid command is not included in the output. The full command schema is in the README.

Each successful command produces a JSON result. The dossier includes charges, validity dates, pending quarters, challans with status history, transfers and migrations. Other reports are the daily registration register, challan ageing and licence report. Money uses integer rupees. Percentage calculations use decimal arithmetic; refund alone is rounded down as explicitly stated.

## Domain model

`Engine` owns vehicles, challans, issued marks, payment references, ordered series, and offence rules. A vehicle contains identity, owner, registration state, tax charges, document validity, fitness and permit records, NOC, hypothecation, transfer history, and migration history. A challan contains offence, time, base amount, repeat flag, evidence, licence assignment, contest, resolution, payment, and status history. Services reject invalid transitions through `RuleError`. Reports compute time-driven statuses for the requested date.

The `rules.py` module contains pure slab, tax, fee, depreciation, refund and calendar calculations. The `engine.py` module owns state and eligibility checks. `__main__.py` reads files, applies commands and writes results. The test suite drives public commands and checks observable outcomes.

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

The vehicle compliance state is `ACTIVE` after permanent registration, `NON_COMPLIANT` after temporary expiry without a mark, and `BLOCKED` while a court-referred challan is unresolved. A court resolution removes the block. Fitness and permit each retain their own validity dates; an expired one denies a dependent service without changing the mark.

```mermaid
stateDiagram-v2
  [*] --> TEMPORARY: temporary registration
  [*] --> ACTIVE: permanent registration
  TEMPORARY --> ACTIVE: permanent mark or auction
  TEMPORARY --> NON_COMPLIANT: 30-day expiry
  NON_COMPLIANT --> ACTIVE: permanent mark or auction
  ACTIVE --> BLOCKED: unresolved court referral
  NON_COMPLIANT --> BLOCKED: unresolved court referral
  BLOCKED --> ACTIVE: court resolution and permanent mark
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
| BR-07 | Transport annual rates are LMV_TRANSPORT Rs 1,500/seat, HGV Rs 1,000/tonne laden weight, BUS Rs 2,500/seat; quarterly tax is one-fourth rounded up to Rs 10. |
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
| BR-21 | New-state re-registration issues a new mark and charges lifetime tax on price depreciated 7% per completed year, capped at 70%. |
| BR-22 | Old-state unused lifetime tax is refunded pro-rata over 15 years, rounded down, only after NOC utilisation confirmation within 12 months. |
| BR-23 | Fines: NO_HELMET Rs 1,000; SPEEDING Rs 1,000 LMV/Rs 2,000 others; RED_LIGHT Rs 1,000; NO_INSURANCE Rs 2,000 first/Rs 4,000 repeat; DRUNK_DRIVING Rs 10,000. Other same-code repeats within 12 months double up to Rs 10,000; dismissed offences do not count. |
| BR-24 | Challans move from ISSUED to ESCALATED on day 61 with 50% surcharge, then COURT_REFERRED on day 91; court referral blocks RTO services. |
| BR-25 | Contest freezes the clock for up to 30 days pending decision. |
| BR-26 | Identified-driver points apply to licence; unidentified camera points go to owner after a 15-day nomination period. |
| BR-27 | Points are helmet 2, speeding 3, red light 3 and drunk driving 5; 12 points in a rolling 24 months suspend a licence six months; a second suspension within five years revokes it. |
| BR-28 | Helmet offence disqualifies licence for three months; drunk driving refers directly to court. |
| BR-29 | Valid insurance or PUC dated on/before offence, produced within 15 days, waives the matching challan. |
| BR-30 | RTO services require insurance valid on application date and PUC valid for the next 30 days. |
| BR-31 | Dossier, daily registration register, challan ageing, and licence reports expose computed state for a date. |
| BR-32 | Payment requires exact due amount and a globally unique reference. |

## Required boundary scenarios

| Scenario from brief | Expected design outcome |
| --- | --- |
| Price exactly Rs 50,000 | 2W remains in 10% slab. |
| Price exactly Rs 5 lakh | LMV_PRIVATE remains in 13% slab. |
| Price exactly Rs 20 lakh | LMV_PRIVATE uses 17%; luxury cess begins only above that price. |
| EV on sunset date | 5% road tax; zero cess. |
| Fitness exactly 60 days early | Application accepted; renewal keeps original anniversary. |
| Fitness one day late | Rs 50 late fee; new period begins on inspection date. |
| Fancy number next in sequence | Allocator skips it; only eligible auction can issue it. |
| Transfer on sale day 30 | No delay fee. Day 31 begins Rs 300 first part-month charge. |
| Migration exactly 10 completed years after first registration | 70% depreciation cap; new tax on 30% of original price. |
| Challan paid on day 60 at 23:59 | Original fine, no 50% escalation. |
| Same challan on day 61 | 50% surcharge applies. |
| Points reach exactly 12 | Six-month suspension begins. |
| Oldest point offence passes 24-month boundary next day | That offence no longer contributes to current rolling points. |

## Open values and interpretation decisions

The assignment omits registration/fitness/permit fee amounts, the complete 12-code offence master, expired-PUC fine, detailed series/fancy file layout, and the visible expected-output schema. These are configuration values or adapters to reconcile when Week 2 files arrive. The sample configuration is illustrative, not an official fee notification. We interpret slab percentages as a single rate on the full ex-showroom price (not progressive marginal taxation), exactly as the threshold wording suggests. Tax and cesses are computed separately from price. A calendar quarter begins 1 Jan, 1 Apr, 1 Jul or 1 Oct. A contest pauses escalation for at most 30 days, ending earlier on decision. The migration refund uses remaining calendar days through the 15th registration anniversary divided by all days in that 15-year period. These decisions are recorded so they can be changed if the supplied expected outputs establish a different convention.

## Named module ownership and team tasks

Harshdeep is building the software on his laptop. Each person below has a named domain area to review, document and explain in the viva. These assignments are **not code authorship claims**. The detailed handoff is in `TEAM_TASKS.md`.

| Team member | Assigned area and rule IDs | Assigned work and evidence |
| --- | --- | --- |
| Harshdeep Sharma | All code and tests; lead registration, road/transport tax, cess, series and auction explanation (BR-01 to BR-11). | Implement `rto/`, integrate the command format, run tests, and own the repository. |
| Laya Shaju | Review and document fitness, permit, transfer, hypothecation and migration (BR-12 to BR-22 and service gate BR-30). | Check service outputs and edge cases; maintain diagrams and final design PDF; explain the area in viva. |
| Aanon Thomas Lino | Review and document challans, licence points, reports and reconciliation (BR-23 to BR-29, BR-31 and BR-32). | Check offence clock and points, maintain README/decision log and demo plan, and explain the area in viva. |

This split reflects the current sole-build arrangement. The capstone also requires individual commits and a live code change from every member; documentation review alone does not satisfy that expectation. Laya and Aanon need genuine edits and practice on the areas they present. Cross-cutting BR-30 is implemented by Harshdeep and checked by Laya for services. The weekly handoff is in `TEAM_TASKS.md`.

## Implementation and verification at Week 4

`rto/rules.py` contains pure charge and date calculations; `rto/engine.py` owns vehicle, challan and licence state; `rto/__main__.py` reads ordered JSONL commands and writes JSON results. The repository includes a 42-command synthetic scenario, 38 automated tests, and `RULE_TEST_MATRIX.md` linking BR-01 through BR-32 to tests. The guided demo in `demo/run_demo.py` shows the main flow and two date boundaries. The sample input and offence master supplied for evaluation are still unavailable, so this verification cannot establish exact agreement with the official expected outputs.

## Week 1 review checklist

- [x] Glossary of domain terms.
- [x] Class/domain diagram.
- [x] Main-entity state diagrams (challan and vehicle compliance).
- [x] Numbered register of every explicit business rule (BR-01 through BR-32).
- [x] Explicit treatment of every listed boundary case.
- [x] Language and command-file contract recorded.
- [x] Named domain areas and weekly tasks assigned to all three team members, with Harshdeep recorded as sole current code implementer.
- [ ] All three team members confirm ownership and review the design.
- [ ] Submit the PDF to the assigned reviewer on the team thread, then capture review comments/approval.
