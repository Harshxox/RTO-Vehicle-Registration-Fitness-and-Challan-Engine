# Week 4 final submission record - AI-024 / PS-077

## Local deliverables

| Requirement | Evidence | Status |
| --- | --- | --- |
| README and runnable repository | `README.md`, `rto/`, `examples/` | Ready locally |
| Updated design document (PDF) | `Final_Design_AI-024_PS-077.pdf`, editable Word source and `DESIGN.md` | Updated PDF ready; team/mentor review pending |
| Test suite and rule traceability | `tests/`, `requirements-dev.txt`, `RULE_TEST_MATRIX.md` | 38 passing tests; BR-01 to BR-32 mapped; one-command pytest run |
| Decision log | `DECISIONS.md` | 20 one-line decisions with reasons |
| Five-minute main-flow and two-edge-case demo | [Drive recording](https://drive.google.com/file/d/1d_bc8Imf5juSVkK1Osfs4VpRQA9UALEv/view?usp=drivesdk), `demo/run_demo.py`, `demo/DEMO_SCRIPT.md` | Recording and viewable link exist; duration is 3:42.9, so the five-minute requirement remains pending |
| One-page summary and viva preparation | `PROJECT_SUMMARY.md`, `VIVA_GUIDE.md` | Ready locally; viva attendance pending |

## Verification commands

From the repository root:

```bash
python -m unittest discover -s tests -v
python -m pytest -q
python -m rto --config examples/config.json --commands examples/week2_commands.jsonl --output week2-results.json
python demo/run_demo.py --auto
```

The synthetic scenario processes 42 commands and the guided demo exercises an EV on the exemption sunset date and challan payment at day 60 23:59 versus day 61 00:00. A separate synthetic scale run processed 400 vehicles, 150 fancy numbers and 900 challans. The official sample files, 12-code offence master and expected outputs have not been received, so an exact comparison against the evaluator's data is still open.

## External submission steps

1. Git repository published at **https://github.com/Harshxox/RTO-Vehicle-Registration-Fitness-and-Challan-Engine**. Its name differs from the `AI-024-PS-077` naming requested in the assignment brief; the team should confirm that the provided destination is accepted.
2. The current [shareable Drive recording](https://drive.google.com/file/d/1d_bc8Imf5juSVkK1Osfs4VpRQA9UALEv/view?usp=drivesdk) is 3:42.9 and shows the actual run and two edge cases. Record a genuine approximately five-minute version using `demo/DEMO_SCRIPT.md`, upload it, and replace this link before final submission.
3. Have Laya and Aanon review their assigned domain areas, make their own real, traceable repository contributions and practise a live code change. Their commits and review evidence are **pending**.
4. Reply on the original team assignment email thread with subject **AI-024 – Final Submission**, repository URL and demo video URL. The reply is **not sent**.
5. Attend each student's scheduled viva. Schedule and attendance are **pending**.

The local implementation is by Harshdeep. Assignment of review and presentation areas to teammates does not establish code authorship. The current video URL is real and viewable, but its duration is below the assignment requirement.

A ready-to-fill reply is in `SUBMISSION_EMAIL_DRAFT.md`.
