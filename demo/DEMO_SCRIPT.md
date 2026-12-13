# Five-minute screen-recorded demo plan

Record the terminal while running `python demo/run_demo.py` from the repository root. The program pauses between sections so Harshdeep can narrate and show the relevant source file or output. Use `python demo/run_demo.py --auto` for a quick technical check without pauses. Record the **actual terminal session and narration**; a generated transcript alone is not a screen recording.

| Time | Screen action | Narration cue |
| --- | --- | --- |
| 0:00-0:30 | Show README, repository folders and the `python -m unittest discover -s tests -v` command. | “This is a Python command-file RTO engine. It computes registration, tax, fitness, permits, transfer, migration, challans and licence consequences without a UI.” |
| 0:30-1:15 | Start `python demo/run_demo.py`; show the 42-command run. | “Each command has a date and action. The engine rejects invalid transitions and writes JSON results in order.” |
| 1:15-2:00 | Section 2: registration, road tax and marks. | Explain GST exclusion, Rs 5 lakh private slab, fancy `0002` skip and auction reserve. |
| 2:00-3:00 | Section 3: taxi, transfer and migration. | Point to nine paid quarters, failed fitness plus free re-test, five-year permit, financier NOC, 30-day transfer, 70% depreciation and refund. |
| 3:00-3:35 | Section 4: challan and report results. | Explain paid/waived/court outcomes, daily register and nominated-driver points. |
| 3:35-4:10 | Section 5: EV sunset edge. | “The day before sunset is 0% road tax; the sunset date itself is 5%. EV cess stays zero.” |
| 4:10-4:45 | Section 6: day 60 versus 61 edge. | “Payment at 23:59 on day 60 is Rs 1,000; at 00:00 on day 61 the 50% surcharge makes it Rs 1,500.” |
| 4:45-5:00 | Show `RULE_TEST_MATRIX.md` and final test summary. | “All 32 numbered rules have linked tests. The official evaluation files were not supplied, so synthetic data is marked as such.” |

The [current Drive recording](https://drive.google.com/file/d/1d_bc8Imf5juSVkK1Osfs4VpRQA9UALEv/view?usp=drivesdk) shows the main flow and two edge cases but runs 3:42.9. Record a genuine approximately five-minute version before final submission and replace that link in `FINAL_SUBMISSION.md` and `SUBMISSION_EMAIL_DRAFT.md`.

Before recording, increase terminal font size, hide personal notifications, and keep the repository and test output visible. The video should include the real program run and two edge cases. Save the recording outside the Git repository if it exceeds hosting limits, then put its shareable URL in `FINAL_SUBMISSION.md` and the final email. Do not claim another member narrated or coded a part they did not.
