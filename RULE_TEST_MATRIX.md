# Week 3 rule-to-test matrix

This matrix maps every design rule ID to an observable test. Run all tests with `python -m unittest discover -s tests -v`. The tests use the synthetic configuration because the official Week 2 sample and visible expected outputs have not been received.

| Rule | Main test method | Observable assertion |
| --- | --- | --- |
| BR-01 | `test_br01_registration_rejects_incomplete_and_invalid_values`; `test_invalid_command_reports_line_and_writes_no_partial_output` | Rejects invalid class, price, GST, dimensions, owner and mark-series start without registering a vehicle or writing partial CLI output. |
| BR-02 | `test_br02_br03_full_slab_edges_and_gst_exclusion` | 2W Rs 50,000, Rs 1 lakh and above use 10%, 12% and 18%; GST does not affect tax. |
| BR-03 | `test_br02_br03_full_slab_edges_and_gst_exclusion` | LMV private Rs 5 lakh, Rs 10 lakh, Rs 20 lakh and above use the stated slabs. |
| BR-04 | `test_tax_boundaries_ev_sunset_and_cess`; `test_br04_br06_ev_exemption_and_private_green_renewal` | Sunset date is taxable; EV has no cess. |
| BR-05 | `test_br05_br07_cess_and_transport_class_rates` | Diesel and luxury cesses apply to price above the threshold. |
| BR-06 | `test_br04_br06_ev_exemption_and_private_green_renewal`; `test_private_fitness_green_tax_and_late_cap` | Older private LMV pays Rs 5,000, 2W Rs 1,000, EV zero. |
| BR-07 | `test_br05_br07_cess_and_transport_class_rates` | LMV transport, HGV and BUS quarterly rates round up to Rs 10. |
| BR-08 | `test_quarterly_tax_late_and_fitness_block`; `test_transport_late_fee_cap_and_puc_service_gate` | Late tax rises by part-month, caps at 20%, and two unpaid quarters block fitness. |
| BR-09 | `test_fancy_skip_auction_and_temporary_expiry`; `test_series_rollover` | Fancy number skipped and 9999 rolls to next series. |
| BR-10 | `test_br10_all_fancy_reserve_tiers` | Bids one rupee below each of the three tier reserves fail; exact reserve succeeds. |
| BR-11 | `test_fancy_skip_auction_and_temporary_expiry` | Expired temporary registration is NON_COMPLIANT; permanent allocation restores a mark. |
| BR-12 | `test_fitness_boundary_retest_and_late_fee`; `test_private_fitness_green_tax_and_late_cap` | New transport gets two years, renewal one year; older private renewal lasts five years. |
| BR-13 | `test_br13_on_time_application_preserves_anniversary_after_inspection` | One day before the 60-day window fails; day 60 application keeps anniversary even if inspection is later. |
| BR-14 | `test_fitness_boundary_retest_and_late_fee`; `test_br14_free_retest_expires_after_15_days` | Day 15 re-test is free, day 16 is charged, late fee uses Rs 50/day and caps. |
| BR-15 | `test_permit_and_transfer_hypothecation`; `test_full_command_file` | Fresh CONTRACT/GOODS permits run five years; annual authorisation renews. |
| BR-16 | `test_br15_br16_permit_lapse_after_six_months`; `test_br16_permit_requires_paid_tax_and_valid_documents` | Lapse over six months costs twice renewal fee; unpaid tax or expired insurance blocks permit. |
| BR-17 | `test_br17_br18_pending_challan_threshold_and_2w_fee`; `test_permit_and_transfer_hypothecation` | Rs 2,000 pending is allowed; above Rs 2,000 and hypothecation block transfer. |
| BR-18 | `test_br17_br18_pending_challan_threshold_and_2w_fee`; `test_transfer_day_31_and_past_dossier` | 2W fee Rs 150; transfer on day 30 has no delay fee, day 31 adds Rs 300. |
| BR-19 | `test_permit_and_transfer_hypothecation` | Transfer is blocked until financier NOC and hypothecation termination. |
| BR-20 | `test_br20_noc_requires_tax_and_no_pending_challans` | Unpaid quarter or pending challan denies NOC; cleared vehicle receives one. |
| BR-21 | `test_migration_depreciation_and_refund`; `test_full_command_file` | Ten years reaches 70% depreciation cap; new tax and new mark are issued. |
| BR-22 | `test_br22_refund_confirmation_12_month_deadline`; `test_full_command_file` | Confirmation at 12 months permits rounded-down refund; one day later fails. |
| BR-23 | `test_br23_dismissal_and_12_month_repeat_window`; `test_br23_supplied_offence_master_replaces_defaults`; `test_repeat_insurance_fine_and_helmet_disqualification` | Dismissal removes repeat count; same-day repeat doubles; outside 12 months resets; supplied 12-code master is authoritative; insurance fixed repeat is Rs 4,000. |
| BR-24 | `test_br24_day_60_61_payment_and_court_stop`; `test_court_block_and_reconciliation` | Day 60 at 23:59 pays base, day 61 pays surcharge, day 91 court status stops accrual and blocks services. |
| BR-25 | `test_br25_contest_freezes_clock_and_uphold_resumes` | Contest freezes at most 30 days, even if decision comes later. |
| BR-26 | `test_br26_camera_owner_fallback_and_nomination_deadline` | Camera points go to owner on day 16 absent nomination; timely nomination redirects; late nomination fails. |
| BR-27 | `test_points_rolling_window_and_second_suspension` | Exactly 12 suspends, oldest point rolls off next day, second suspension within five years revokes. |
| BR-28 | `test_repeat_insurance_fine_and_helmet_disqualification`; `test_court_block_and_reconciliation` | Helmet disqualifies for three months; drunk driving goes directly to court. |
| BR-29 | `test_br29_puc_document_waiver_and_invalid_proof`; `test_camera_points_rolling_and_waiver`; `test_challan_history_and_document_deadline` | Valid on-date PUC or insurance proof within 15 days waives; late or invalid proof fails. |
| BR-30 | `test_br30_br32_insurance_gate_and_payment_reconciliation`; `test_br30_transport_tax_gate_and_atomic_document_update`; `test_transport_late_fee_cap_and_puc_service_gate` | Expired insurance or insufficient PUC blocks service; invalid document update leaves state unchanged. |
| BR-31 | `test_full_command_file`; `test_challan_history_and_document_deadline` | Dossier, daily register, ageing and licence report return dated state and histories. |
| BR-32 | `test_br30_br32_insurance_gate_and_payment_reconciliation` | Underpayment and reused payment reference fail; exact unique payments reconcile. |

## Explicit edge-case checklist

The brief's named cases are exercised by tests: exact Rs 50,000, Rs 5 lakh and Rs 20 lakh; EV on sunset date; fitness exactly 60 days before and one day after expiry; fancy number skipped; transfer on day 30; depreciation at 10 completed years; day 60 23:59 versus day 61 challan payment; and 12-point rollover at the 24-month boundary. The official expected-output files remain the final external comparison gate.
