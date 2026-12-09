# AI-024 team task handoff

This is the working division for PS-077. **Harshdeep is building the entire software implementation on his laptop.** Laya and Aanon have named domain areas to review, document and explain. These assignments do not claim they wrote existing code. Each person should confirm or request changes before the design PDF is submitted.

| Member | Assigned project area | Concrete deliverables |
| --- | --- | --- |
| **Harshdeep Sharma** | All software code, integration and tests; lead explanation of registration, tax, cess and marks (BR-01 to BR-11). | Implement and fix `rto/`, run all tests and sample commands, own the repository, merge genuine teammate changes, and demonstrate the main flow. |
| **Laya Shaju** | Domain review and PDF documentation for fitness, permits, transfer, hypothecation, NOC and migration (BR-12 to BR-22 and BR-30 service checks). | Check those rules against the brief and output examples; maintain class/state diagrams and design PDF; prepare a service boundary checklist and explain those flows in the viva. Send corrections to Harshdeep for implementation. |
| **Aanon Thomas Lino** | Domain review, tests and presentation for challans, offence master, licence points, payment reconciliation and reports (BR-23 to BR-29, BR-31, BR-32). | Check offence amounts, deadlines and rolling points against the brief; maintain README/decision log and demo plan; prepare challan/report boundary cases and explain those flows in the viva. Send corrections to Harshdeep for implementation. |

## Weekly handoff

| Week | Harshdeep | Laya | Aanon |
| --- | --- | --- | --- |
| **1 - design** | Confirm Python, tax assumptions and input contract; integrate rule register. | Verify glossary, diagrams and service rules; export the agreed design PDF. | Verify offence and points rules, boundary matrix and test plan. |
| **2 - core flows** | Build registration, marks, tax and integrated command flows; share repository. | Review fitness, permit, transfer and migration happy-path outputs. | Review challan, licence and report happy-path outputs. |
| **3 - full rules** | Implement and fix all rules; reconcile official sample files when available. | Review service edge cases, NOC/refund and document gates; record discrepancies. | Review escalation, contest, points and payment edge cases; record discrepancies. |
| **4 - final** | Run full suite, integrate final repository and lead software demo. | Finalise design PDF and explain service area in viva. | Finalise README, decision log and demo evidence; explain challan area in viva. |

## Week 1 handoff

1. Harshdeep shares the design PDF and repository folder with Laya and Aanon, and confirms that Python 3.10+ is the team language.
2. Laya checks all service and migration rules against the original assignment email, then marks corrections in the editable design and exports the approved PDF.
3. Aanon checks all offence, challan and licence rules and the edge-case matrix, then records any ambiguous rule in the decision log.
4. All three confirm the named modules and can explain their flow and one boundary case. Harshdeep submits the agreed PDF on the assignment thread and records mentor feedback.

## Evidence expected by the capstone

The assignment expects each member to have traceable repository commits and to make a live code change in their own module during the viva. Harshdeep's sole-build arrangement does **not** satisfy that expectation by itself. Laya and Aanon should make their own real, reviewable edits and commits, ideally including a small code or test change in the area they present. Do not attribute Harshdeep's existing commits to them or fabricate commit authorship.

The Week 2 sample input and expected output files are still unavailable. Once received, each owner compares their module's outputs and records any interpretation change in `DECISIONS.md`.
