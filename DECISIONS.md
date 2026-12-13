# Decision log

1. Chose Python 3.10+ because standard-library decimal and date arithmetic support deterministic rule calculations.
2. Used JSONL commands so input order and each operation are inspectable in a viva.
3. Rejected out-of-order commands to prevent ambiguous event history.
4. Kept ex-showroom price and GST separate; tax uses only the former.
5. Used `Decimal` for percentages to avoid binary floating-point rounding.
6. Rounded charges to whole rupees half-up, except refund, which the brief explicitly rounds down.
7. Treated tax slabs as a single rate on the full price because the brief says a rate for each price band.
8. Used calendar quarters for transport tax and made the first quarter due on registration day so tax is not due before registration.
9. Skipped fancy numbers in ordinary allocation and required a tier-reserve auction so reserved marks cannot be issued accidentally.
10. Preserved the original fitness expiry anniversary for early renewals so renewing early does not shorten validity.
11. Computed challan escalation from elapsed time so querying a date does not mutate state.
12. Included contest time in a paused clock for at most 30 days or until decision so disputes delay escalation only as allowed.
13. Assigned camera points to the owner only after the full 15-day nomination window so a driver can be named first.
14. Computed rolling licence points from offence events for every report date so old points leave the 24-month window.
15. Used a 15-year calendar-day fraction for the old-state road-tax refund so unused tax is proportional to remaining validity.
16. Made unspecified administrative fees configurable rather than claiming official values.
17. Used exact challan payment and unique reference validation for reconciliation.
18. Re-registration after NOC issues the next available permanent mark and retains the prior mark so past dossiers remain explainable.
19. Validated registration fields and configured series ranges before state changes so malformed input fails clearly.
20. Used the fitness application date for lateness and anniversary retention so inspection delays do not penalise an on-time applicant.
