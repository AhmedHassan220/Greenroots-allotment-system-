# Test Report – GreenRoots Allotment Management System

| Item | Detail |
|---|---|
| Version | 1.1 (Sprint 4, Tkinter GUI added) |
| Date | 26 November 2026 |
| Framework | `unittest` (Python standard library). The tests also run under `pytest`. |
| Result | **142 tests, 142 passed** after fixing defects DEF-01 to DEF-04 |

## 1. How to run the tests

From the project folder (Python 3.12+):

```bash
python -m unittest discover -s tests -t . -v
```

In PyCharm, right-click the `tests` folder and choose **Run 'Python tests in tests'**. Take a screenshot of the green result for the report.

The 15 GUI tests open hidden Tkinter windows, so they need a desktop (Windows, macOS or Linux with a display). On a computer without a display they are reported as **skipped**, not failed, and the other 127 tests still run.

## 2. Test strategy and coverage by level

| Level | Folder | What is tested | Tests |
|---|---|---|---|
| **Class (unit)** | `tests/unit` | Each model, validator, money helper, repository, ID generator, observer, factory, calculator, builder and processor, in isolation | 69 |
| **Component** | `tests/component` | Each service working with real in-memory repositories and the business rules BR-01 to BR-13, plus the facade methods added for the GUI | 50 |
| **Application** | `tests/application` | Complete user scenarios through `GreenRootsFacade`, exactly as the GUI uses it (lifecycle, Observer events, atomicity, cascade rules, demo data consistency) | 8 |
| **GUI** | `tests/gui` | The Tkinter screens driven from code with the demo data: tabs, tables, forms, error messages, Observer refresh, filters, receipts | 15 |
| **Total** | | | **142** |

Design for testability:
- **Fixed clock:** services receive a `today_provider`, and the tests inject a fixed date (25 Nov 2026), so date rules (BR-05, payment dates) give the same result on any day.
- **Simulated processor:** `PaymentProcessor(decline_rate=1.0)` is injected to test declined payments without any bank.
- **Fresh state:** `app_factory.build_application()` creates new in-memory repositories for every test, so tests never affect each other.
- **Fictitious data:** tests use `example.com` emails and the Ofcom drama number range `07700 900xxx`.
- **GUI without clicking:** message boxes are replaced with `unittest.mock` objects and forms are not made modal, so a test can fill in a form, press its Save button in code and check the result. Windows are hidden (`withdraw()`).

## 3. Defect log

DEF-01 to DEF-03 were found while reviewing the code against the requirements. Each was first reproduced by a **failing regression test**, then fixed. DEF-04 was found in Sprint 4 the first time the GUI was run; it was fixed at once and two regression tests were added, which fail if the bug is put back (checked as mutant M7 below).

| ID | Defect | How found | Cause | Fix | Regression test | Status |
|---|---|---|---|---|---|---|
| **DEF-01** | Multi-line announcement and site descriptions lost their line breaks. "Line one.\nLine two." was saved as "Line one. Line two." | Code review: the GUI will use a multi-line Text box for descriptions | `require_text()` always collapsed all whitespace, including newlines | Added a `multiline` option that keeps line breaks and tidies each line. Used for announcement, site and facility descriptions. | UT-69, CT-46 | Fixed |
| **DEF-02** | An empty amount ("", " ", ".", "£") was converted to £0.00 instead of being rejected | Boundary-value review of `pounds_to_pence()` | An empty whole-pounds part defaulted to "0" | Empty input now raises `ValidationError("Amount is required…")` | UT-68 | Fixed |
| **DEF-03** | Ending an allocation with a **future** end date freed the plot immediately, so it could be allocated twice | Review of BR-02 against `AllocationService.end()` | `end()` accepted any date on or after the start date | End dates after today are rejected; new business rule BR-13 | CT-47 | Fixed |
| **DEF-04** | Opening the Reports screen crashed with "Site All was not found" | First run of the GUI (Sprint 4) | The filter option "All sites" was read as a site ID, because `id_from_choice()` takes the first word of a combobox entry | Options that are not records are now written in brackets, e.g. "(all sites)" and "(none)", and `id_from_choice()` returns no ID for them | GT-01, GT-14 | Fixed |

The failing test run before the fixes reported `FAILED (failures=6, errors=1)` across the 4 new regression tests. The run after the fixes reported `OK` for all 124 tests.

## 4. Test effectiveness check (mutation testing)

To check that the tests detect real mistakes, five deliberate bugs ("mutants") were introduced one at a time and the suite was run without cached bytecode (`python -B`):

| Mutant (deliberate bug) | Result | Detected by |
|---|---|---|
| Standard member limit changed from 2 to 3 | Detected | UT-22, CT-17 |
| Half-up rounding replaced with Python's banker's rounding | Detected | UT-17, UT-65 |
| Instalment remainder no longer added to the last instalment | Detected | UT-45, CT-31 |
| BR-08 debt check removed from `remove_plot_holder` | Detected | AT-04 |
| Occupied-plot check removed from `AllocationService.allocate` | **Not detected (equivalent mutant)** | `Plot.mark_occupied()` still raises `PlotUnavailableError` (UT-25), so behaviour is unchanged. This is **defence in depth**: the rule is enforced in both the service and the model. |

**Sprint 4 (GUI):** the same check was repeated for the presentation layer.

| Mutant (deliberate bug) | Result | Detected by |
|---|---|---|
| M6: `BaseView` no longer subscribes to the facade | Detected (5 failures) | GT-02, GT-04 and others |
| M7: DEF-04 put back (only "(none)" treated as "no ID") | Detected (1 failure, 14 errors) | GT-01, and every GUI test because the Reports screen cannot open |
| M8: a form stays open after a successful save | **Not detected at first** | No test checked that the form closes. GT-07 was strengthened (`assertFalse(dialog.winfo_exists())`) and the mutant is now detected. |

M8 showed a real gap in the tests, which was closed. This is why the check is worth doing: a passing suite only proves something if it fails when the code is wrong.

**Problem solved during this check:** the first attempt reported misleading results. Python reused stale `.pyc` bytecode, because a restored file had the same size and timestamp as the mutated version. The check was repeated after deleting `__pycache__` and using `python -B`.

## 5. Static checks

- `pyflakes`: no unused imports, undefined names or unused variables.
- `pycodestyle --max-line-length=120`: no style warnings.
- Only modules allowed by the brief are imported: `abc` and `datetime` are pending tutor confirmation (DD-07); `enum`, `math`, `random`, `tkinter` and `unittest` (including `unittest.mock`) are listed in the brief.

## 6. Test catalogue

| ID | Level | Test | What is checked | Requirements | Result |
|---|---|---|---|---|---|
| UT-01 | Class (unit) | `test_validators_and_money.test_strips_and_collapses_spaces` | Text input is trimmed and inner spaces collapsed. | – | Pass |
| UT-02 | Class (unit) | `test_validators_and_money.test_rejects_empty_blank_and_none` | Empty, blank or missing text is rejected. | – | Pass |
| UT-03 | Class (unit) | `test_validators_and_money.test_rejects_text_that_is_too_long` | Text longer than the limit is rejected. | – | Pass |
| UT-04 | Class (unit) | `test_validators_and_money.test_optional_text_allows_empty` | Optional text returns '' for empty input. | – | Pass |
| UT-05 | Class (unit) | `test_validators_and_money.test_valid_emails_are_lower_cased` | Valid emails are accepted and lower-cased. | – | Pass |
| UT-06 | Class (unit) | `test_validators_and_money.test_invalid_emails_are_rejected` | Badly formed emails are rejected. | – | Pass |
| UT-07 | Class (unit) | `test_validators_and_money.test_phone_numbers_are_normalised` | UK numbers are normalised to 11 digits; +44 becomes 0. | – | Pass |
| UT-08 | Class (unit) | `test_validators_and_money.test_invalid_phone_numbers_are_rejected` | Numbers with letters or the wrong length are rejected. | – | Pass |
| UT-09 | Class (unit) | `test_validators_and_money.test_positive_number_accepts_numeric_strings` | Numbers given as text are converted. | – | Pass |
| UT-10 | Class (unit) | `test_validators_and_money.test_positive_number_rejects_bad_values` | Zero, negative, non-numeric, NaN, booleans and values over the maximum are rejected. | – | Pass |
| UT-11 | Class (unit) | `test_validators_and_money.test_int_in_range` | Whole numbers must be inside the allowed range. | – | Pass |
| UT-12 | Class (unit) | `test_validators_and_money.test_dates_accept_iso_strings_and_date_objects` | Dates can be ISO strings or date objects; other formats are rejected. | – | Pass |
| UT-13 | Class (unit) | `test_validators_and_money.test_parse_enum_by_member_name_or_value` | Enumerations can be chosen by member, name or label, ignoring case. | – | Pass |
| UT-14 | Class (unit) | `test_validators_and_money.test_format_pence` | Pence are shown as pounds with separators. | – | Pass |
| UT-15 | Class (unit) | `test_validators_and_money.test_pounds_to_pence` | Pound amounts are converted to pence without float errors. | – | Pass |
| UT-16 | Class (unit) | `test_validators_and_money.test_pounds_to_pence_rejects_bad_input` | Negative, non-numeric or over-precise amounts are rejected. | – | Pass |
| UT-17 | Class (unit) | `test_validators_and_money.test_round_half_up` | Half pennies round up (banker's rounding is not used). | – | Pass |
| UT-18 | Class (unit) | `test_people_and_sites.test_person_and_plot_holder_are_abstract` | Abstract classes cannot be instantiated. | – | Pass |
| UT-19 | Class (unit) | `test_people_and_sites.test_site_manager_role` | A site manager is a Person with the Site Manager role. | – | Pass |
| UT-20 | Class (unit) | `test_people_and_sites.test_update_contact_is_all_or_nothing` | A failed update leaves every field unchanged (encapsulation). | – | Pass |
| UT-21 | Class (unit) | `test_people_and_sites.test_properties_are_read_only` | Attributes cannot be assigned directly. | – | Pass |
| UT-22 | Class (unit) | `test_people_and_sites.test_membership_rules_are_polymorphic` | Each member type supplies its own limit and discount (LSP). | – | Pass |
| UT-23 | Class (unit) | `test_people_and_sites.test_concessionary_member_needs_a_reason` | A concessionary member must have a concession reason. | – | Pass |
| UT-24 | Class (unit) | `test_people_and_sites.test_new_plot_is_available` | A new plot starts as Available. | – | Pass |
| UT-25 | Class (unit) | `test_people_and_sites.test_cannot_occupy_an_occupied_plot` | BR-01: an occupied plot cannot be occupied again. | BR-01 | Pass |
| UT-26 | Class (unit) | `test_people_and_sites.test_occupied_plot_cannot_be_made_unavailable` | An occupied plot cannot be taken out of use. | – | Pass |
| UT-27 | Class (unit) | `test_people_and_sites.test_invalid_sizes_are_rejected` | Plot size must be a positive number up to 5000 m². | – | Pass |
| UT-28 | Class (unit) | `test_people_and_sites.test_update_validates_before_changing` | A failed update leaves the plot unchanged. | – | Pass |
| UT-29 | Class (unit) | `test_people_and_sites.test_site_creates_and_owns_plots` | The site creates its plots (Creator) and they record the site ID. | – | Pass |
| UT-30 | Class (unit) | `test_people_and_sites.test_duplicate_and_missing_plots` | Duplicate plot IDs are rejected and missing plots raise NotFoundError. | – | Pass |
| UT-31 | Class (unit) | `test_people_and_sites.test_list_plots_returns_a_copy` | Changing the returned list does not change the site (encapsulation). | – | Pass |
| UT-32 | Class (unit) | `test_people_and_sites.test_occupied_plot_cannot_be_removed` | BR-07: an occupied plot cannot be removed. | BR-07 | Pass |
| UT-33 | Class (unit) | `test_people_and_sites.test_occupancy_and_area` | Occupancy counts and total area are calculated from the plots. | – | Pass |
| UT-34 | Class (unit) | `test_people_and_sites.test_facilities` | Facilities are added, found and removed; duplicate names are rejected. | – | Pass |
| UT-35 | Class (unit) | `test_people_and_sites.test_only_site_managers_can_be_assigned` | assign_manager accepts a SiteManager or None only. | – | Pass |
| UT-36 | Class (unit) | `test_allocation_charge_payment.test_new_allocation_is_active` | A new allocation is active with no end date. | – | Pass |
| UT-37 | Class (unit) | `test_allocation_charge_payment.test_end_keeps_history` | Ending sets ENDED and the end date (DD-04). | DD-04 | Pass |
| UT-38 | Class (unit) | `test_allocation_charge_payment.test_cannot_end_before_start_or_twice` | End date before the start, or ending twice, is rejected. | – | Pass |
| UT-39 | Class (unit) | `test_allocation_charge_payment.test_ended_allocation_cannot_be_changed_or_transferred` | An ended allocation is read-only. | – | Pass |
| UT-40 | Class (unit) | `test_allocation_charge_payment.test_rejects_wrong_types` | An allocation needs a real plot holder and plot. | – | Pass |
| UT-41 | Class (unit) | `test_allocation_charge_payment.test_total_and_lines` | Total = rent - discount + levy; the breakdown lists every part. | – | Pass |
| UT-42 | Class (unit) | `test_allocation_charge_payment.test_no_discount_line_for_standard_members` | A zero discount is not shown. | – | Pass |
| UT-43 | Class (unit) | `test_allocation_charge_payment.test_invalid_breakdowns` | Negative amounts, floats and discounts above the rent are rejected. | – | Pass |
| UT-44 | Class (unit) | `test_allocation_charge_payment.test_one_off_is_a_single_amount` | A one-off plan has one instalment for the full total. | – | Pass |
| UT-45 | Class (unit) | `test_allocation_charge_payment.test_instalments_absorb_the_remainder_in_the_last_payment` | BR-10: 11500p in 3 instalments is 3833 + 3833 + 3834. | BR-10 | Pass |
| UT-46 | Class (unit) | `test_allocation_charge_payment.test_instalment_count_must_be_2_to_4` | BR-10: only 2, 3 or 4 instalments are allowed. | BR-10 | Pass |
| UT-47 | Class (unit) | `test_allocation_charge_payment.test_status_moves_from_unpaid_to_part_paid_to_paid` | Status and balance are recalculated after every payment (FR-E4). | FR-E4 | Pass |
| UT-48 | Class (unit) | `test_allocation_charge_payment.test_payment_must_match_the_next_amount_due` | BR-09/BR-10: a wrong amount is rejected and nothing changes. | BR-09/BR-10 | Pass |
| UT-49 | Class (unit) | `test_allocation_charge_payment.test_cannot_pay_a_paid_charge` | A fully paid charge accepts no more payments. | – | Pass |
| UT-50 | Class (unit) | `test_allocation_charge_payment.test_plan_is_fixed_after_first_payment` | The payment plan cannot change once a payment is made. | – | Pass |
| UT-51 | Class (unit) | `test_allocation_charge_payment.test_payment_for_another_charge_is_rejected` | A payment must reference this charge. | – | Pass |
| UT-52 | Class (unit) | `test_allocation_charge_payment.test_payments_list_is_a_copy` | The payment list cannot be changed from outside. | – | Pass |
| UT-53 | Class (unit) | `test_allocation_charge_payment.test_invalid_payments` | Payments need a positive whole-pence amount and a known method. | – | Pass |
| UT-54 | Class (unit) | `test_allocation_charge_payment.test_receipt_render` | A receipt renders its number, date and lines. | – | Pass |
| UT-55 | Class (unit) | `test_allocation_charge_payment.test_announcement_update_and_summary` | Announcements validate their fields and can be updated. | – | Pass |
| UT-56 | Class (unit) | `test_infrastructure.test_add_get_exists_count` | Records are stored and found by ID. | – | Pass |
| UT-57 | Class (unit) | `test_infrastructure.test_duplicate_and_missing_ids` | Duplicate IDs are rejected; missing IDs raise NotFoundError with the entity name. | – | Pass |
| UT-58 | Class (unit) | `test_infrastructure.test_remove_find_and_copy` | remove, find and find_first work; get_all returns a copy in insertion order. | – | Pass |
| UT-59 | Class (unit) | `test_infrastructure.test_sequences_per_prefix` | BR-11: each prefix has its own counter and zero-padded width. | BR-11 | Pass |
| UT-60 | Class (unit) | `test_infrastructure.test_invalid_prefix` | Prefixes must be upper-case letters. | – | Pass |
| UT-61 | Class (unit) | `test_infrastructure.test_notifies_objects_and_functions` | Observers with update() and plain functions are both notified. | – | Pass |
| UT-62 | Class (unit) | `test_infrastructure.test_rejects_invalid_observer` | An object that cannot receive events is rejected. | – | Pass |
| UT-63 | Class (unit) | `test_infrastructure.test_factory_creates_the_right_subclass` | The factory chooses the subclass from the membership type. | – | Pass |
| UT-64 | Class (unit) | `test_infrastructure.test_calculator_standard_and_concessionary` | Charge rules: 250 m² standard = £115.00, 125 m² concessionary = £40.00. | – | Pass |
| UT-65 | Class (unit) | `test_infrastructure.test_calculator_rounds_half_up_and_uses_injected_rates` | Fractional pence round half up; different rates can be injected (no Singleton). | – | Pass |
| UT-66 | Class (unit) | `test_infrastructure.test_receipt_builder_needs_a_payment` | Builder: build() without a payment fails. | – | Pass |
| UT-67 | Class (unit) | `test_infrastructure.test_processor_simulates_declines` | With a 100% decline rate cards are declined but cash is accepted. | – | Pass |
| UT-68 | Class (unit) | `test_validators_and_money.test_empty_amount_is_rejected` | DEF-02 regression: an empty amount must not be read as £0. | DEF-02 | Pass (failed before fix) |
| UT-69 | Class (unit) | `test_validators_and_money.test_multiline_text_keeps_line_breaks` | DEF-01 regression: long text keeps its line breaks but trims each line. | DEF-01 | Pass (failed before fix) |
| CT-01 | Component | `test_site_and_holder_services.test_add_site_generates_id_and_assigns_manager` | New sites get system IDs and their manager (FR-A1, FR-A3). | FR-A1, FR-A3 | Pass |
| CT-02 | Component | `test_site_and_holder_services.test_site_names_are_unique_ignoring_case` | A second site with the same name is rejected. | – | Pass |
| CT-03 | Component | `test_site_and_holder_services.test_unknown_manager_is_rejected` | Assigning a manager that does not exist raises NotFoundError. | – | Pass |
| CT-04 | Component | `test_site_and_holder_services.test_manager_in_use_cannot_be_removed` | A manager who still manages a site cannot be removed. | – | Pass |
| CT-05 | Component | `test_site_and_holder_services.test_plots_have_unique_system_ids_and_locations` | FR-B1: plot IDs are unique across all sites; a location is used once per site. | FR-B1 | Pass |
| CT-06 | Component | `test_site_and_holder_services.test_list_plots_by_site_and_status` | FR-B4: plots can be listed by site and by status. | FR-B4 | Pass |
| CT-07 | Component | `test_site_and_holder_services.test_occupied_plot_cannot_be_made_available_or_removed` | Occupied plots can only be freed by ending the allocation (BR-07). | BR-07 | Pass |
| CT-08 | Component | `test_site_and_holder_services.test_site_with_occupied_plots_cannot_be_removed` | BR-06: removing a site with occupied plots is blocked. | BR-06 | Pass |
| CT-09 | Component | `test_site_and_holder_services.test_facilities_through_the_service` | FR-A4: facilities are added, updated and removed. | FR-A4 | Pass |
| CT-10 | Component | `test_site_and_holder_services.test_register_creates_correct_subclass` | FR-C1/C2: registration uses the factory and generates IDs. | FR-C1/C2 | Pass |
| CT-11 | Component | `test_site_and_holder_services.test_email_must_be_unique` | Two holders cannot share an email address. | – | Pass |
| CT-12 | Component | `test_site_and_holder_services.test_search_and_filter` | Holders can be searched by name/email/ID and filtered by type. | – | Pass |
| CT-13 | Component | `test_site_and_holder_services.test_update_holder` | Details can be updated; a standard member has no concession reason. | – | Pass |
| CT-14 | Component | `test_allocation_service.test_allocate_marks_plot_occupied_and_stores_record` | FR-D1/D2: a valid allocation is stored with today's date and occupies the plot. | FR-D1/D2 | Pass |
| CT-15 | Component | `test_allocation_service.test_occupied_plot_is_rejected_and_nothing_changes` | BR-01/BR-02 (US-06): an occupied plot cannot be allocated to someone else. | BR-01/BR-02, US-06 | Pass |
| CT-16 | Component | `test_allocation_service.test_unavailable_plot_is_rejected` | BR-01: a plot under maintenance cannot be allocated. | BR-01 | Pass |
| CT-17 | Component | `test_allocation_service.test_standard_member_limit_is_two` | BR-04: a standard member may hold 2 plots, not 3. | BR-04 | Pass |
| CT-18 | Component | `test_allocation_service.test_concessionary_member_limit_is_one` | BR-04: a concessionary member may hold 1 plot. | BR-04 | Pass |
| CT-19 | Component | `test_allocation_service.test_ended_allocations_do_not_count_towards_the_limit` | After ending an allocation the holder can take another plot. | – | Pass |
| CT-20 | Component | `test_allocation_service.test_start_date_limit` | BR-05: start date may be up to 30 days ahead, not 31. | BR-05 | Pass |
| CT-21 | Component | `test_allocation_service.test_unknown_holder_or_plot` | BR-03: only registered holders and existing plots can be allocated. | BR-03 | Pass |
| CT-22 | Component | `test_allocation_service.test_end_frees_plot_and_keeps_history` | FR-D4/DD-04: ending frees the plot; the record stays as ENDED. | FR-D4, DD-04 | Pass |
| CT-23 | Component | `test_allocation_service.test_transfer_moves_to_available_plot_only` | FR-D3: transfer frees the old plot and occupies the new one; an occupied target is rejected. | FR-D3 | Pass |
| CT-24 | Component | `test_allocation_service.test_change_start_date` | FR-D3: the allocation date can be corrected within BR-05. | FR-D3, BR-05 | Pass |
| CT-25 | Component | `test_allocation_service.test_delete_frees_plot` | Deleting a mistaken allocation removes it and frees the plot. | – | Pass |
| CT-26 | Component | `test_finance_services.test_charges_use_the_documented_rules` | FR-E1/E2: 250 m² standard = £115.00; 125 m² concessionary = £40.00. | FR-E1/E2 | Pass |
| CT-27 | Component | `test_finance_services.test_one_charge_per_allocation_per_year` | A second charge for the same year is rejected; another year is allowed. | – | Pass |
| CT-28 | Component | `test_finance_services.test_outstanding_totals` | FR-E4: outstanding balances per holder and overall. | FR-E4 | Pass |
| CT-29 | Component | `test_finance_services.test_one_off_payment_pays_in_full_and_issues_receipt` | FR-F1/F4/F5: paying the full amount updates the balance and returns a receipt. | FR-F1/F4/F5 | Pass |
| CT-30 | Component | `test_finance_services.test_wrong_amount_is_rejected_without_side_effects` | BR-09: an amount that is not the amount due is rejected and nothing is recorded. | BR-09 | Pass |
| CT-31 | Component | `test_finance_services.test_instalment_plan_from_unpaid_to_paid` | FR-F2/BR-10: three instalments of £38.33, £38.33, £38.34 pay the charge. | FR-F2, BR-10 | Pass |
| CT-32 | Component | `test_finance_services.test_plan_cannot_change_after_first_payment` | The payment arrangement is fixed once paying has started. | – | Pass |
| CT-33 | Component | `test_finance_services.test_payment_dates_are_validated` | Payments cannot be dated in the future or before the allocation started. | – | Pass |
| CT-34 | Component | `test_finance_services.test_history_is_sorted_and_filtered` | FR-G4: payment history is oldest first and can be filtered by holder. | FR-G4 | Pass |
| CT-35 | Component | `test_finance_services.test_unknown_receipt` | Looking up a missing receipt raises NotFoundError. | – | Pass |
| CT-36 | Component | `test_finance_services.test_declined_card_payment_records_nothing` | FR-F3: a (simulated) declined card payment raises PaymentError and changes nothing. | FR-F3 | Pass |
| CT-37 | Component | `test_reports_and_announcements.test_publish_defaults_to_today_and_general` | FR-H1: announcements belong to a site and default to today and General. | FR-H1 | Pass |
| CT-38 | Component | `test_reports_and_announcements.test_publish_validation` | Unknown sites, categories and empty titles are rejected. | – | Pass |
| CT-39 | Component | `test_reports_and_announcements.test_lists_are_newest_first_and_filtered` | FR-H3: lists are newest first and can be filtered by site and category. | FR-H3 | Pass |
| CT-40 | Component | `test_reports_and_announcements.test_update_and_remove` | Announcements can be edited and removed. | – | Pass |
| CT-41 | Component | `test_reports_and_announcements.test_system_overview` | FR-G1/G2/G5: headline counts and money totals. | FR-G1/G2/G5 | Pass |
| CT-42 | Component | `test_reports_and_announcements.test_occupancy_rows_show_current_holder` | FR-G2: one row per plot with status and holder. | FR-G2 | Pass |
| CT-43 | Component | `test_reports_and_announcements.test_outstanding_balances_and_holder_details` | FR-G3/G5: only holders who owe money are listed, largest first. | FR-G3/G5 | Pass |
| CT-44 | Component | `test_reports_and_announcements.test_charges_and_payment_history` | FR-G4: charges with status and the payment history. | FR-G4 | Pass |
| CT-45 | Component | `test_reports_and_announcements.test_site_summary` | FR-G6: a summary for one site. | FR-G6 | Pass |
| CT-46 | Component | `test_reports_and_announcements.test_description_keeps_paragraphs` | DEF-01 regression: announcement descriptions keep their line breaks. | DEF-01 | Pass (failed before fix) |
| CT-47 | Component | `test_allocation_service.test_end_date_cannot_be_in_the_future` | DEF-03 regression: a future end date is rejected and the plot stays occupied. | DEF-03 | Pass (failed before fix) |
| CT-48 | Component | `test_facade_gui_support.test_today_uses_the_injected_clock` | facade.today() returns the same injected date the services use (GUI default dates). | – | Pass |
| CT-49 | Component | `test_facade_gui_support.test_receipt_can_be_found_again_by_transaction` | A receipt can be shown again later from its payment's transaction reference (FR-F5). | FR-F5 | Pass |
| CT-50 | Component | `test_facade_gui_support.test_get_announcement_by_id` | An announcement can be looked up by its ID; an unknown ID raises NotFoundError. | – | Pass |
| AT-01 | Application | `test_end_to_end.test_full_lifecycle_from_site_to_receipt` | Site -> plot -> holder -> allocation -> charge -> instalments -> receipt -> reports. | – | Pass |
| AT-02 | Application | `test_end_to_end.test_observers_are_told_about_changes` | Observer: each change notifies subscribers with the right event. | – | Pass |
| AT-03 | Application | `test_end_to_end.test_failed_operations_do_not_notify_or_change_data` | A rejected request changes nothing and sends no event (NFR-02). | NFR-02 | Pass |
| AT-04 | Application | `test_end_to_end.test_holder_with_plot_or_debt_cannot_be_removed` | BR-08: remove a holder only when they hold no plot and owe nothing. | BR-08 | Pass |
| AT-05 | Application | `test_end_to_end.test_site_removal_rules_and_cascade` | BR-06: a site with occupied plots stays; once freed it is removed with its announcements. | BR-06 | Pass |
| AT-06 | Application | `test_end_to_end.test_delete_allocation_only_before_payment` | A mistaken allocation can be deleted with its charge, but not after a payment. | – | Pass |
| AT-07 | Application | `test_end_to_end.test_allocation_is_rolled_back_if_charge_creation_fails` | Atomicity: if the charge cannot be created, the allocation is undone. | – | Pass |
| AT-08 | Application | `test_end_to_end.test_demo_data_is_consistent` | Demo data loads and every report agrees with the others. | – | Pass |
| GT-01 | GUI | `test_gui.test_id_is_read_from_the_start_of_a_choice` | Combobox entries give their ID; bracketed options such as '(all sites)' give none (DEF-04). | DEF-04 | Pass (fails if the bug is put back) |
| GT-02 | GUI | `test_gui.test_window_has_one_tab_per_screen_and_every_view_observes_the_facade` | Six screens are created and each one (plus the status bar) subscribes to the facade. | – | Pass |
| GT-03 | GUI | `test_gui.test_screens_show_the_demo_data` | Every main table is filled from the facade. | – | Pass |
| GT-04 | GUI | `test_gui.test_views_refresh_when_the_facade_reports_a_change` | Observer: a change made through the facade appears on screen without any refresh call. | – | Pass |
| GT-05 | GUI | `test_gui.test_closing_the_window_unsubscribes_every_observer` | Destroyed views stop observing the facade (no leaks, no calls to dead widgets). | – | Pass |
| GT-06 | GUI | `test_gui.test_unexpected_errors_show_a_message_instead_of_a_stack_trace` | NFR-01/NFR-02: an unexpected error in a callback is reported in a message box. | NFR-01, NFR-02 | Pass |
| GT-07 | GUI | `test_gui.test_add_site_through_the_form` | Filling in and submitting the Add site form creates the site and closes the form. | – | Pass |
| GT-08 | GUI | `test_gui.test_invalid_input_keeps_the_form_open_and_changes_nothing` | A validation error is shown and the form stays open so the user can correct it. | – | Pass |
| GT-09 | GUI | `test_gui.test_allocate_plot_shows_the_new_charge` | Allocating through the form creates the allocation and reports its charge breakdown. | – | Pass |
| GT-10 | GUI | `test_gui.test_business_rule_errors_are_shown_not_raised` | BR-04 refused in the GUI: a holder at the plot limit gets a message, nothing changes. | BR-04 | Pass |
| GT-11 | GUI | `test_gui.test_removing_a_holder_with_a_plot_is_refused_with_a_message` | BR-08 through run_action: the error is shown and the holder is kept. | BR-08 | Pass |
| GT-12 | GUI | `test_gui.test_record_payment_shows_a_receipt` | The payment form is pre-filled with the amount due; paying shows the receipt. | – | Pass |
| GT-13 | GUI | `test_gui.test_plot_holder_search_and_membership_filter` | Search by text and filter by membership type. | – | Pass |
| GT-14 | GUI | `test_gui.test_report_site_filter` | Occupancy report for all sites and for one site (regression test for DEF-04). | DEF-04 | Pass (fails if the bug is put back) |
| GT-15 | GUI | `test_gui.test_selecting_a_site_shows_its_plots` | The plots tab follows the selected site. | – | Pass |
