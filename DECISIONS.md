# Decision log

1. Chose Python 3.10+ because standard-library decimal and date arithmetic support deterministic rule calculations.
2. Used JSONL commands so input order and each operation are inspectable in a viva.
3. Rejected out-of-order commands to prevent ambiguous event history.
4. Kept ex-showroom price and GST separate; tax uses only the former.
5. Used `Decimal` for percentages to avoid binary floating-point rounding.
6. Rounded charges to whole rupees half-up, except refund, which the brief explicitly rounds down.
7. Treated tax slabs as a single rate on the full price because the brief says a rate for each price band.
8. Used calendar quarters for transport tax and made the first quarter due on registration day.
9. Skipped fancy numbers in ordinary allocation and required a tier-reserve auction to issue one.
10. Preserved the original fitness expiry anniversary for early renewals.
11. Computed challan escalation from elapsed time so querying a date does not mutate state.
12. Included contest time in a paused clock for at most 30 days or until decision.
13. Assigned camera points to the owner only after the full 15-day nomination window.
14. Computed rolling licence points from offence events for every report date.
15. Used a 15-year calendar-day fraction for the old-state road-tax refund.
16. Made unspecified administrative fees configurable rather than claiming official values.
17. Used exact challan payment and unique reference validation for reconciliation.
18. Re-registration after NOC issues the next available permanent mark and retains the prior mark in history.
19. Validated registration fields and configured series ranges before state changes so malformed input fails clearly.
20. Used the fitness application date for lateness and anniversary retention, even when inspection occurs later.
21. Kept the Week 1 design PDF as a checkpoint artifact and generated a separate final design PDF from the updated editable design.
22. Used a guided terminal demo with real engine execution and two date boundaries; a video link will be recorded only after an actual screen capture is made.
