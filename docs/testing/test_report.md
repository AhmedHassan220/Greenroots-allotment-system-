# Test Report – GreenRoots Allotment Management System

| Item | Detail |
|---|---|
| Version | 2.0 (Sprint 6 – simplified design, focused test suite) |
| Date | 1 December 2026 |
| Framework | `unittest` (Python standard library). The tests also run under `pytest`. |
| Result | **70 tests, 70 passed** |

## 1. How to run the tests

From the project folder (Python 3.12+):

```bash
python -m unittest discover -s tests -t . -v
```

In PyCharm or VS Code, run the tests in the `tests` folder. Take a screenshot of the result for the report.

The 11 GUI tests open hidden Tkinter windows, so they need a desktop. On a computer without a display they are **skipped**, not failed. The export tests write files to `tests/_test_output/`, which is deleted after each test and ignored by Git (`tempfile` is not an allowed module, so `os` is used).

## 2. Test strategy and coverage by level

| Level | Folder | What is tested | Tests |
|---|---|---|---|
| **Class (unit)** | `tests/unit` | Validators, money helpers, people, plots, sites, charge breakdown, payment plan, maintenance charge, repository, observer, factory, calculator, processor, exporter | 25 |
| **Component** | `tests/component` | Each service with real in-memory repositories: sites, holders, allocations (BR-01 to BR-05, BR-13), charges, payments, reports, announcements, CSV export | 27 |
| **Application** | `tests/application` | Complete scenarios through `GreenRootsFacade`, as the GUI uses it: full lifecycle, failed requests change nothing, removal rules, atomicity, demo data | 7 |
| **GUI** | `tests/gui` | The Tkinter screens driven from code: tabs, Observer refresh, theme, forms, error messages, receipts, filters, export warning | 11 |
| **Total** | | | **70** |

**Sprint 6 change:** the suite was reduced from 155 to 70 tests. Tests that checked the same behaviour twice, and tests of the optional features that were removed (JSON export, charts, sorting), were deleted. Every business rule, every defect regression and every layer is still covered (§3), and the mutation check (§5) was repeated on the smaller suite.

Design for testability:
- **Fixed clock:** services receive a `today_provider`; the tests inject 25 Nov 2026, so date rules give the same result on any day.
- **Simulated processor:** `PaymentProcessor(decline_rate=1.0)` tests declined payments without any bank.
- **Fresh state:** `build_application()` creates new in-memory repositories for every test.
- **Sample data:** generated test records use `example.com` emails and the Ofcom drama number range `07700 900xxx`; the named sample people match the demo data (for example Bilal Ahmed, site manager Ahmad).
- **GUI without clicking:** message boxes are replaced with `unittest.mock` objects and forms are not made modal, so a test can fill in a form and press Save in code.

## 3. Business rule coverage

| Rule | Tested by |
|---|---|
| BR-01 Occupied or unavailable plots cannot be allocated | UT-11, CT-07, CT-08 |
| BR-02 One active allocation per plot | CT-07 |
| BR-03 Only registered plot holders | CT-08 |
| BR-04 Plot limit: 2 standard, 1 concessionary | UT-10, CT-09, CT-10, GT-08 |
| BR-05 Start date at most 30 days ahead | CT-11 |
| BR-06 A site with occupied plots cannot be removed | CT-03, AT-04 |
| BR-07 An occupied plot cannot be removed | UT-12 |
| BR-08 A holder with a plot or debt cannot be removed | AT-03 |
| BR-09 A payment must equal the amount due | UT-18, CT-17 |
| BR-10 1 to 4 payments; last instalment takes the remainder; plan fixed after first payment | UT-15, UT-16, CT-18, CT-19 |
| BR-11 System-generated unique IDs | CT-01, CT-02, CT-05 |
| BR-12 Required text, valid email/phone, unique names and emails | UT-01, UT-03, CT-06, GT-07 |
| BR-13 An allocation cannot end in the future | CT-13 |

## 4. Defect log

DEF-01 to DEF-03 were found while reviewing the code against the requirements (Sprints 2–3). Each was first reproduced by a **failing regression test**, then fixed. DEF-04 was found in Sprint 4 the first time the GUI was run; it was fixed at once and regression tests were added, which fail if the bug is put back (mutant M9).

| ID | Defect | How found | Fix | Regression tests | Status |
|---|---|---|---|---|---|
| **DEF-01** | Multi-line descriptions lost their line breaks | Code review (the GUI uses a multi-line text box) | `require_text(multiline=True)` keeps line breaks | UT-02, CT-22 | Fixed |
| **DEF-02** | An empty amount ("", ".", "£") was read as £0.00 | Boundary-value review of `pounds_to_pence()` | Empty input raises `ValidationError` | UT-06 | Fixed |
| **DEF-03** | Ending an allocation with a future date freed the plot at once, so it could be allocated twice | Review of BR-02 against `AllocationService.end()` | Future end dates are rejected (new rule BR-13) | CT-13 | Fixed |
| **DEF-04** | The Reports screen crashed: the filter option "All sites" was read as a site ID | First run of the GUI | Non-record options are written in brackets ("(all sites)") and give no ID | GT-01, GT-10 | Fixed |

## 5. Test effectiveness check (mutation testing)

To check that the tests find real mistakes, 14 deliberate bugs ("mutants") were put into the simplified code one at a time, and the whole suite was run each time without cached bytecode (`python -B`).

| Mutant (deliberate bug) | Result | Detected by |
|---|---|---|
| M1 Standard member limit changed from 2 to 3 | Detected | UT-10, CT-09, GT-08 |
| M2 Half-up rounding replaced by banker's rounding | Detected | UT-07 |
| M3 Instalment remainder not added to the last payment | Detected | UT-15, CT-18, GT-09 |
| M4 BR-08 debt check removed | Detected | AT-03 |
| M5 Occupied-plot check removed from `AllocationService.allocate` | **Not detected (equivalent mutant)** | `Plot.mark_occupied()` still refuses an occupied or unavailable plot, so behaviour does not change. This is **defence in depth**: the rule is enforced in the model and the service (DD-09). |
| M6 DEF-01 put back (line breaks collapsed) | Detected | UT-02, CT-22, GT-06 |
| M7 DEF-02 put back (empty amount = £0) | Detected | UT-06 |
| M8 DEF-03 put back (future end date allowed) | Detected | CT-13 |
| M9 DEF-04 put back | Detected | GT-01 and every other GUI test (the Reports screen cannot open) |
| M10 `BaseView` does not subscribe to the facade | Detected | GT-02, GT-03, GT-06, GT-09 |
| M11 A form stays open after a successful save | Detected | GT-06 |
| M12 Money columns not converted to pounds in CSV | Detected | CT-26 |
| M13 Export without the personal-data warning | Detected | GT-11 |
| M14 A file error while writing a CSV is not turned into `DataExportError` | Detected | UT-25 |

**Result:** 13 of 14 mutants detected; the 14th is equivalent. The smaller suite is as effective as the larger one for these bugs.

**What earlier checks taught us:** in Sprint 4 a mutant like M11 was *not* detected at first, and in Sprint 5 one like M14 was not either. In both cases a test was strengthened (GT-06 now checks that the form closes; UT-25 now covers an existing folder where the file should go). In Sprint 2 the first attempt gave misleading results because Python reused stale `.pyc` files, which is why `python -B` is used.

## 6. Static checks

- `pyflakes`: no unused imports, undefined names or unused variables.
- `pycodestyle --max-line-length=120`: no style warnings.
- Only modules allowed by the brief are imported: `csv`, `enum`, `math`, `os`, `random`, `tkinter` and `unittest` (including `unittest.mock`), plus `abc` and `datetime` (DD-07).

## 7. Test catalogue

| ID | Level | Test | What is checked | Requirements | Result |
|---|---|---|---|---|---|
| UT-01 | Class (unit) | `test_validators_and_money.test_rejects_empty_blank_and_none` | Empty, blank or missing text is rejected. | – | Pass |
| UT-02 | Class (unit) | `test_validators_and_money.test_multiline_text_keeps_line_breaks` | DEF-01 regression: long text keeps its line breaks but trims each line. | DEF-01 | Pass (failed before fix) |
| UT-03 | Class (unit) | `test_validators_and_money.test_invalid_phone_numbers_are_rejected` | Numbers with letters or the wrong length are rejected. | – | Pass |
| UT-04 | Class (unit) | `test_validators_and_money.test_dates_accept_iso_strings_and_date_objects` | Dates can be ISO strings or date objects; other formats are rejected. | – | Pass |
| UT-05 | Class (unit) | `test_validators_and_money.test_pounds_to_pence` | Pound amounts are converted to pence without float errors. | – | Pass |
| UT-06 | Class (unit) | `test_validators_and_money.test_empty_amount_is_rejected` | DEF-02 regression: an empty amount must not be read as £0. | DEF-02 | Pass (failed before fix) |
| UT-07 | Class (unit) | `test_validators_and_money.test_round_half_up` | Half pennies round up (banker's rounding is not used). | – | Pass |
| UT-08 | Class (unit) | `test_people_and_sites.test_person_and_plot_holder_are_abstract` | Abstract classes cannot be instantiated. | – | Pass |
| UT-09 | Class (unit) | `test_people_and_sites.test_update_contact_is_all_or_nothing` | A failed update leaves every field unchanged (encapsulation). | – | Pass |
| UT-10 | Class (unit) | `test_people_and_sites.test_membership_rules_are_polymorphic` | Each member type supplies its own limit and discount (LSP). | – | Pass |
| UT-11 | Class (unit) | `test_people_and_sites.test_cannot_occupy_an_occupied_plot` | BR-01: an occupied plot cannot be occupied again. | BR-01 | Pass |
| UT-12 | Class (unit) | `test_people_and_sites.test_occupied_plot_cannot_be_removed` | BR-07: an occupied plot cannot be removed. | BR-07 | Pass |
| UT-13 | Class (unit) | `test_people_and_sites.test_occupancy_and_area` | Occupancy counts and total area are calculated from the plots. | – | Pass |
| UT-14 | Class (unit) | `test_allocation_charge_payment.test_total_and_lines` | Total = rent - discount + levy; the breakdown lists every part. | – | Pass |
| UT-15 | Class (unit) | `test_allocation_charge_payment.test_instalments_absorb_the_remainder_in_the_last_payment` | BR-10: 11500p in 3 instalments is 3833 + 3833 + 3834. | BR-10 | Pass |
| UT-16 | Class (unit) | `test_allocation_charge_payment.test_payment_count_must_be_1_to_4` | BR-10: a charge is paid in 1 payment (in full) or 2 to 4 instalments; nothing else. | BR-10 | Pass |
| UT-17 | Class (unit) | `test_allocation_charge_payment.test_status_moves_from_unpaid_to_part_paid_to_paid` | Status and balance are recalculated after every payment (FR-E4). | FR-E4 | Pass |
| UT-18 | Class (unit) | `test_allocation_charge_payment.test_payment_must_match_the_next_amount_due` | BR-09/BR-10: a wrong amount is rejected and nothing changes. | BR-09/BR-10 | Pass |
| UT-19 | Class (unit) | `test_infrastructure.test_duplicate_and_missing_ids` | Duplicate IDs are rejected; missing IDs raise NotFoundError with the entity name. | – | Pass |
| UT-20 | Class (unit) | `test_infrastructure.test_notifies_objects_and_functions` | Observers with update() and plain functions are both notified. | – | Pass |
| UT-21 | Class (unit) | `test_infrastructure.test_factory_creates_the_right_subclass` | The factory chooses the subclass from the membership type. | – | Pass |
| UT-22 | Class (unit) | `test_infrastructure.test_calculator_standard_and_concessionary` | Charge rules: 250 m² standard = £115.00, 125 m² concessionary = £40.00. | – | Pass |
| UT-23 | Class (unit) | `test_infrastructure.test_processor_simulates_declines` | With a 100% decline rate cards are declined but cash is accepted. | – | Pass |
| UT-24 | Class (unit) | `test_exporter.test_csv_has_a_header_in_column_order` | CSV rows are written under a header in the given column order; extra keys are ignored. | – | Pass |
| UT-25 | Class (unit) | `test_exporter.test_file_errors_become_friendly_export_errors` | A missing file name or an impossible path raises DataExportError (a GreenRootsError), never OSError. | – | Pass |
| CT-01 | Component | `test_site_and_holder_services.test_add_site_generates_id_and_assigns_manager` | New sites get system IDs and their manager (FR-A1, FR-A3). | FR-A1, FR-A3 | Pass |
| CT-02 | Component | `test_site_and_holder_services.test_plots_have_unique_system_ids_and_locations` | FR-B1: plot IDs are unique across all sites; a location is used once per site. | FR-B1 | Pass |
| CT-03 | Component | `test_site_and_holder_services.test_site_with_occupied_plots_cannot_be_removed` | BR-06: removing a site with occupied plots is blocked. | BR-06 | Pass |
| CT-04 | Component | `test_site_and_holder_services.test_facilities_through_the_service` | FR-A4: facilities are added, updated and removed. | FR-A4 | Pass |
| CT-05 | Component | `test_site_and_holder_services.test_register_creates_correct_subclass` | FR-C1/C2: registration uses the factory and generates IDs. | FR-C1/C2 | Pass |
| CT-06 | Component | `test_site_and_holder_services.test_email_must_be_unique` | Two holders cannot share an email address. | – | Pass |
| CT-07 | Component | `test_allocation_service.test_occupied_plot_is_rejected_and_nothing_changes` | BR-01/BR-02 (US-06): an occupied plot cannot be allocated to someone else. | BR-01/BR-02, US-06 | Pass |
| CT-08 | Component | `test_allocation_service.test_unavailable_plot_and_unregistered_holder_are_rejected` | BR-01: a plot under maintenance cannot be allocated. BR-03: only registered holders can. | BR-01, BR-03 | Pass |
| CT-09 | Component | `test_allocation_service.test_standard_member_limit_is_two` | BR-04: a standard member may hold 2 plots, not 3. | BR-04 | Pass |
| CT-10 | Component | `test_allocation_service.test_concessionary_member_limit_is_one` | BR-04: a concessionary member may hold 1 plot. | BR-04 | Pass |
| CT-11 | Component | `test_allocation_service.test_start_date_limit` | BR-05: start date may be up to 30 days ahead, not 31. | BR-05 | Pass |
| CT-12 | Component | `test_allocation_service.test_end_frees_plot_and_keeps_history` | FR-D4/DD-04: ending frees the plot; the record stays as ENDED. | FR-D4, DD-04 | Pass |
| CT-13 | Component | `test_allocation_service.test_end_date_cannot_be_in_the_future` | DEF-03 regression: a future end date is rejected and the plot stays occupied. | DEF-03 | Pass (failed before fix) |
| CT-14 | Component | `test_allocation_service.test_transfer_moves_to_available_plot_only` | FR-D3: transfer frees the old plot and occupies the new one; an occupied target is rejected. | FR-D3 | Pass |
| CT-15 | Component | `test_finance_services.test_charges_use_the_documented_rules` | FR-E1/E2: 250 m² standard = £115.00; 125 m² concessionary = £40.00. | FR-E1/E2 | Pass |
| CT-16 | Component | `test_finance_services.test_one_off_payment_pays_in_full_and_issues_receipt` | FR-F1/F4/F5: paying the full amount updates the balance and returns a receipt. | FR-F1/F4/F5 | Pass |
| CT-17 | Component | `test_finance_services.test_wrong_amount_is_rejected_without_side_effects` | BR-09: an amount that is not the amount due is rejected and nothing is recorded. | BR-09 | Pass |
| CT-18 | Component | `test_finance_services.test_instalment_plan_from_unpaid_to_paid` | FR-F2/BR-10: three instalments of £38.33, £38.33, £38.34 pay the charge. | FR-F2, BR-10 | Pass |
| CT-19 | Component | `test_finance_services.test_plan_cannot_change_after_first_payment` | The payment arrangement is fixed once paying has started. | – | Pass |
| CT-20 | Component | `test_finance_services.test_declined_card_payment_records_nothing` | FR-F3: a (simulated) declined card payment raises PaymentError and changes nothing. | FR-F3 | Pass |
| CT-21 | Component | `test_reports_and_announcements.test_lists_are_newest_first_and_filtered` | FR-H3: lists are newest first and can be filtered by site and category. | FR-H3 | Pass |
| CT-22 | Component | `test_reports_and_announcements.test_description_keeps_paragraphs` | DEF-01 regression: announcement descriptions keep their line breaks. | DEF-01 | Pass (failed before fix) |
| CT-23 | Component | `test_reports_and_announcements.test_system_overview` | FR-G1/G2/G5: headline counts and money totals. | FR-G1/G2/G5 | Pass |
| CT-24 | Component | `test_reports_and_announcements.test_outstanding_balances_and_holder_details` | FR-G3/G5: only holders who owe money are listed, largest first. | FR-G3/G5 | Pass |
| CT-25 | Component | `test_reports_and_announcements.test_site_summary` | FR-G6: a summary for one site. | FR-G6 | Pass |
| CT-26 | Component | `test_export.test_each_report_can_be_exported_to_csv` | Every CSV report has one row per report row; money columns become *_gbp in pounds. | – | Pass |
| CT-27 | Component | `test_export.test_unknown_report_is_rejected_and_no_file_is_written` | An unknown report name raises ValidationError before anything is written. | – | Pass |
| AT-01 | Application | `test_end_to_end.test_full_lifecycle_from_site_to_receipt` | Site -> plot -> holder -> allocation -> charge -> instalments -> receipt -> reports. | – | Pass |
| AT-02 | Application | `test_end_to_end.test_failed_operations_do_not_notify_or_change_data` | A rejected request changes nothing and sends no event (NFR-02). | NFR-02 | Pass |
| AT-03 | Application | `test_end_to_end.test_holder_with_plot_or_debt_cannot_be_removed` | BR-08: remove a holder only when they hold no plot and owe nothing. | BR-08 | Pass |
| AT-04 | Application | `test_end_to_end.test_site_removal_rules_and_cascade` | BR-06: a site with occupied plots stays; once freed it is removed with its announcements. | BR-06 | Pass |
| AT-05 | Application | `test_end_to_end.test_delete_allocation_only_before_payment` | A mistaken allocation can be deleted with its charge, but not after a payment. | – | Pass |
| AT-06 | Application | `test_end_to_end.test_allocation_is_rolled_back_if_charge_creation_fails` | Atomicity: if the charge cannot be created, the allocation is undone. | – | Pass |
| AT-07 | Application | `test_end_to_end.test_demo_data_is_consistent` | Demo data loads and every report agrees with the others. | – | Pass |
| GT-01 | GUI | `test_gui.test_id_is_read_from_the_start_of_a_choice` | Combobox entries give their ID; bracketed options such as '(all sites)' give none (DEF-04). | DEF-04 | Pass (fails if the bug is put back) |
| GT-02 | GUI | `test_gui.test_window_has_one_tab_per_screen_and_every_view_observes_the_facade` | Six screens are created and each one (plus the status bar) subscribes to the facade. | – | Pass |
| GT-03 | GUI | `test_gui.test_views_refresh_when_the_facade_reports_a_change` | Observer: a change made through the facade appears on screen without any refresh call. | – | Pass |
| GT-04 | GUI | `test_gui.test_theme_uses_the_agreed_palette_and_a_centred_header` | Black header with the title centred; light blue buttons, green confirm buttons, zinc headings. | – | Pass |
| GT-05 | GUI | `test_gui.test_unexpected_errors_show_a_message_instead_of_a_stack_trace` | NFR-01/NFR-02: an unexpected error in a callback is reported in a message box. | NFR-01, NFR-02 | Pass |
| GT-06 | GUI | `test_gui.test_add_site_through_the_form` | Filling in and submitting the Add site form creates the site and closes the form. | – | Pass |
| GT-07 | GUI | `test_gui.test_invalid_input_keeps_the_form_open_and_changes_nothing` | A validation error is shown and the form stays open so the user can correct it. | – | Pass |
| GT-08 | GUI | `test_gui.test_business_rule_errors_are_shown_not_raised` | BR-04 refused in the GUI: a holder at the plot limit gets a message, nothing changes. | BR-04 | Pass |
| GT-09 | GUI | `test_gui.test_record_payment_shows_a_receipt` | The payment form is pre-filled with the amount due; paying shows the receipt. | – | Pass |
| GT-10 | GUI | `test_gui.test_report_site_filter` | Occupancy report for all sites and for one site (regression test for DEF-04). | DEF-04 | Pass (fails if the bug is put back) |
| GT-11 | GUI | `test_gui.test_export_from_the_menu_warns_about_personal_data` | FR-I3/NFR-07: export only after the privacy warning; cancelling writes nothing. | FR-I3, NFR-07 | Pass |
