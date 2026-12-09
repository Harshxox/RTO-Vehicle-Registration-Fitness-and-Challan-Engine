# AI-024 team task handoff

This is the working division for PS-077. Harshdeep requested named tasks for all three members. It assigns **future responsibility**, not credit for work that has already been completed. Each person should confirm or request changes before the Week 1 PDF is submitted.

| Member | Module accountability | Concrete deliverables |
| --- | --- | --- |
| **Harshdeep Sharma** | Registration, road and transport tax, cess, mark series and fancy auction (BR-01 to BR-11); integration lead. | Maintain `rto/rules.py` and registration/tax functions in `rto/engine.py`; check tax thresholds, EV sunset and mark sequence; integrate the command input and final test run; commit code and tests. |
| **Laya Shaju** | Fitness, permits, transfer, hypothecation, NOC and migration (BR-12 to BR-22 and BR-30 service checks). | Review and correct those `rto/engine.py` functions; add tests for the 60-day fitness window, late fee, 30-day transfer, 10-year depreciation and refund; finalise the design PDF and diagrams; commit reviewed tests or fixes. |
| **Aanon Thomas Lino** | Challans, offence master, licence points, payment reconciliation and reports (BR-23 to BR-29, BR-31, BR-32). | Review and correct challan/report functions and `rto/__main__.py`; add tests for day 60/61, contest freeze, camera nomination and rolling points; maintain README and decision log; prepare 5-minute demo evidence; commit reviewed tests or fixes. |

## Weekly handoff

| Week | Harshdeep | Laya | Aanon |
| --- | --- | --- | --- |
| **1 - design** | Confirm Python, tax assumptions and input contract; integrate rule register. | Verify glossary, diagrams and service rules; export the agreed design PDF. | Verify offence and points rules, boundary matrix and test plan. |
| **2 - core flows** | Registration, marks and tax scenarios; share repository. | Exercise fitness, permit, transfer and migration happy paths; commit reviewed tests or fixes. | Exercise challan, licence and report happy paths; commit reviewed tests or fixes. |
| **3 - full rules** | Reconcile official sample files and integrate all fixes. | Validate service edge cases, NOC/refund and document gates; commit corrections. | Validate escalation, contest, points and payment edge cases; commit corrections. |
| **4 - final** | Run full suite, integrate final branch and lead software demo. | Finalise design PDF and explain service module in viva. | Finalise README, decision log and demo video evidence; explain challan module in viva. |

## Week 1 handoff

1. Harshdeep shares the design PDF and repository folder with Laya and Aanon, and confirms that Python 3.10+ is the team language.
2. Laya checks all service and migration rules against the original assignment email, then marks corrections in the editable design and exports the approved PDF.
3. Aanon checks all offence, challan and licence rules and the edge-case matrix, then records any ambiguous rule in the decision log.
4. All three confirm the named modules and can explain their flow and one boundary case. Harshdeep submits the agreed PDF on the assignment thread and records mentor feedback.

## Evidence expected by the capstone

Each person should have at least one traceable repository commit tied to their module, tests, design review or correction, plus the ability to make a live rule change in their own module during the viva. A PDF-only contribution does not satisfy the individual code expectation stated in the assignment. The current repository commits were made while Harshdeep coordinated the implementation; they should not be presented as separate teammate contributions.

The Week 2 sample input and expected output files are still unavailable. Once received, each owner compares their module's outputs and records any interpretation change in `DECISIONS.md`.
