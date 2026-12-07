# Progress Log

A daily development log, used in place of the Scrum daily stand-up. It records what was done, what comes next and any blockers. Sprint reviews and retrospectives are added at the end of each sprint.

---

## Sprint 0 – Inception

### Monday 23 November 2026

**Done**
- Analysed the CPS7002 Assessment 2 brief and the grading criteria (Pass / Merit / Distinction).
- Reviewed module material on architecture (layered, MVC, MVVM, event-driven), design principles (SOLID, DRY, KISS, GRASP) and design patterns (creational, structural, Observer).
- Created the private GitHub repository `greenroots-allotment-system`.
- Wrote the requirements analysis: actors, functional requirements (a)–(i), non-functional requirements, business rules, draft charge rules, MoSCoW priorities and the initial backlog (US-01 to US-15).
- Wrote the project plan: Agile (Scrum-lite) methodology, layered architecture decision, sprint plan, Git strategy, testing strategy and Definition of Done.
- Created the risk register (R1–R12).
- Defined the project structure following the layered architecture (`models`, `data_access`, `business`, `presentation`, `tests`). The packages are added with the first code.
- Added the README, `.gitignore`, `requirements.txt` and a placeholder `main.py` entry point.

**Decisions**
- Store money as integer pence to prevent floating-point rounding errors (mitigates R7).
- The Administrator actor generalises the Site Manager actor.
- Allocation limit: 2 active plots for standard members, 1 for concessionary members (BR-04).

**Blockers / questions**
- Q1: Are `abc` and `datetime` allowed? (Not listed in the brief, but used in Lecture 6 / SDA3.) → Ask the tutor.
- Q2: AI-use policy section missing from the brief. → Ask the tutor.

**Next (Sprint 1 – 24 Nov)**
- Use case diagram, class diagram and sequence diagram in draw.io.

### Sprint 0 review and retrospective
- **Goal met:** requirements, plan and risks were completed on 23 Nov and uploaded to a first repository through the GitHub website.
- **Went well:** breaking the brief into traceable requirements (FR-A1 to FR-I4) made the scope clear.
- **To improve:** uploading through the website gave little control (one upload stalled and created an empty duplicate commit). Decision: work locally with Git in VS Code instead (see 24 Nov).

---

## Sprint 1 – Design

### Tuesday 24 November 2026

**Done**
- **Use case diagram (D1):** 2 actors with generalisation (Administrator inherits from Site Manager), 14 primary use cases, «include» (validate rules, calculate charge, update balance, generate receipt, select site) and «extend» (instalment plan).
- **Domain class diagram (D2):** 17 classes and 6 enumerations, with attributes, methods, visibility, multiplicities, and inheritance, composition and association relationships.
- **Architecture class diagram (D3):** presentation, business logic and data access layers. Shows the Facade, Factory, Observer and Builder patterns, the generic in-memory repository and the exception hierarchy.
- **Sequence diagram (D4):** Allocate Plot, with an `alt` fragment for the invalid-allocation branch.
- **Design document:** class responsibilities, justification of each relationship type, SOLID/DRY/KISS/GRASP, patterns used and rejected, and design decisions DD-01 to DD-08.
- Requirements traceability updated with the design classes (requirements analysis v1.1).
- **Moved the project to a new repository, `Greenroots-allotment-system-`**, managed with local Git in VS Code. The Sprint 0 files were committed again here on 24 Nov. The earlier web-upload history from 23 Nov remains in the private repository `greenroots-allotment-system`.
- Design work done on branch `docs/uml-design` and merged into `main` through a pull request.

**Problems solved (Git set-up)**
- `git` was not recognised in PowerShell, because Git was not installed. Fixed by installing Git for Windows and restarting VS Code.
- The push failed with "Repository not found". The remote URL used a different name from the repository created on GitHub. Fixed with `git remote set-url origin …` and checked with `git remote -v`.
- Sign-in opened the wrong browser, and the login window was hidden behind VS Code. Fixed by switching Git Credential Manager to device-code login (`credential.gitHubAuthModes device`), entering the code at github.com/login/device.
- The new repository had been created with a README, so its history differed from the local one. The first push used `--force`, which replaced only the auto-generated README.
- Lesson: run one Git command at a time. Pasting several lines together sent a command into the username prompt.

**Decisions**
- Rejected Singleton for `ChargeRates`: it would introduce hidden global state and make tests harder. A plain object is injected instead (design document §6.2).
- `AllotmentSite` owns its plots (aggregate root). There is no separate plot repository (DD-03).
- Allocations are ended, not deleted, to keep history for reports (DD-04).

**Blockers / questions**
- Q1 (`abc`/`datetime`) and Q2 (AI-use policy) are still awaiting the tutor's reply. The design records a fallback (DD-07).

**Next (Sprint 2 – 25–26 Nov)**
- Implement `models` and `data_access`, then the site, holder and allocation services, with unit tests.

### Sprint 1 review and retrospective
- **Goal met:** all four UML diagrams and the design document were produced and merged by pull request.
- **Went well:** designing the classes before coding made Sprint 2 straightforward, because every class already had a defined responsibility.
- **To improve:** the Git set-up took longer than planned. It is now working (device-code login), so later pushes should be quick.

---

## Sprints 2 and 3 – Core domain and finance (combined, see re-plan)

### Wednesday 25 November 2026

**Re-plan:** limited availability later in the week, so Sprints 2 and 3 were done together today. The scope is unchanged (project plan, "Re-plan").

**Done**
- `greenroots/common`: exception hierarchy, validators (email, UK phone, dates, numbers, enums) and money helpers (integer pence, half-up rounding, parsing pounds).
- `greenroots/models`: all 17 domain classes and 6 enumerations from the class diagram, with private attributes, read-only properties and validation in every constructor and update method.
- `greenroots/data_access`: generic `InMemoryRepository` and `IdGenerator`.
- `greenroots/business`: `Observable`, `PlotHolderFactory`, `ChargeRates` and `ChargeCalculator`, `ReceiptBuilder`, `PaymentProcessor` (simulated), and the seven services (site, plot holder, allocation, charge, payment, report, announcement), plus `GreenRootsFacade`.
- `app_factory.build_application()` (composition root) and `demo_data.py` (fictitious data: example.com emails, Ofcom drama phone numbers).
- `main.py` console demonstration: overview, site summaries, outstanding balances, a rejected double allocation and a receipt.
- **124 automated tests** (69 class, 47 component, 8 application), all passing. Mutation check of five deliberate bugs: four were caught, and one equivalent mutant was explained by defence in depth.
- Test report with test catalogue, defect log and mutation results (`docs/testing/test_report.md`).
- Class diagrams updated to v1.1 to match the code. Design document §11 records the refinements. Requirements v1.2.

**Defects found and fixed (test first, then fix)**
- DEF-01: multi-line descriptions lost their line breaks. Fixed with `require_text(multiline=True)`.
- DEF-02: an empty amount was read as £0.00. It is now rejected.
- DEF-03: a future end date freed the plot immediately. New rule BR-13 rejects it.

**Decisions / design refinements**
- R-01: moved `errors` and `validators` into a new `common` package to avoid a circular dependency between models and business.
- R-03: injected `today_provider` so date rules can be tested on any day.
- R-04: a payment must equal the next amount due under its plan (BR-09 clarified). Checked before the simulated processor runs.
- R-05: half-up rounding for pence (Python's `round()` uses banker's rounding).
- R-06: `allocate_plot` is atomic and undoes the allocation if the charge fails.

**Problems solved**
- Mutation results were wrong at first because Python reused stale `.pyc` bytecode. Fixed by clearing `__pycache__` and running `python -B`.
- `pounds_to_pence` avoids `float`, because `float("0.29") * 100` gives 28.999…; the text is parsed digit by digit instead.

**Next (Sprint 4)**
- Tkinter GUI: main window and views for sites and plots, holders, allocations, payments and receipts, reports and announcements. Views subscribe to the facade (Observer). Take screenshots for the report.

### Sprint 2–3 review and retrospective
- **Goal met:** the whole backend works and is tested, two days ahead of the original plan.
- **Went well:** writing a failing regression test before each fix made the defects easy to prove and to close.
- **To improve:** keep each day's push small and regular, so the history shows steady progress.

---

## Sprint 4 – Tkinter user interface

### Thursday 26 November 2026

**Done**
- `greenroots/presentation`: `MainWindow` (header, six tabs, status bar, menu), abstract `BaseView`, shared widgets (`DataTable`, `FormDialog` with `Field`, `TextDialog`) and six screens: Sites & Plots, Plot Holders, Allocations, Charges & Payments, Reports, Announcements.
- Observer wiring: every view subscribes to the facade and refreshes itself when a relevant event arrives. The status bar is a function observer.
- Error handling in the GUI: business errors are shown as messages and forms stay open for correction; unexpected errors are shown in a message box instead of a stack trace (NFR-01, NFR-02).
- Facade: `today()`, `receipt_for_transaction()` and `get_announcement()` added so the views never reach past the facade.
- `main.py` now opens the GUI with the demo data; the console demonstration moved to `console_demo.py`.
- **142 automated tests** (18 new: 3 component, 15 GUI), all passing. The GUI tests drive the screens from code with mocked message boxes, and are skipped on a computer without a display.
- Design document v1.2 (§12 presentation layer), architecture class diagram v1.2, test report v1.1.

**Defect found and fixed**
- DEF-04: the Reports screen crashed on the first run because the filter option "All sites" was read as a site ID. Options that are not records are now written in brackets ("(all sites)"), and two regression tests were added.

**Test effectiveness**
- Repeated the mutation check for the GUI. Three deliberate bugs were introduced. Two were caught. The third (a form that stays open after saving) was not caught at first, so the add-site test was strengthened and now catches it.

**Decisions**
- `BaseView` wraps a `ttk.Frame` instead of inheriting from it, because Tk widgets already have an `update()` method that the Observer's `update(event)` would hide (R-10).
- Dates are typed as YYYY-MM-DD with a hint, because the standard library has no date picker and the brief limits the libraries that may be used.

**Next (Sprint 5)**
- Optional JSON/CSV export (user-initiated), a matplotlib occupancy chart, further UI testing, small refactors and defect fixing.
- Take screenshots of each screen on Windows for the report.

### Sprint 4 review and retrospective
- **Goal met:** all six screens work on top of the facade, with no business rule in the GUI.
- **Went well:** running the GUI early found DEF-04 at once; the shared `FormDialog` and `DataTable` kept every screen short.
- **To improve:** the mutation check found an untested behaviour (M8). Check the "after" state of every action, not only the result.

---

## Sprint 5 – Hardening and optional features

### Friday 27 November 2026

**Done**
- `DataExporter` (data access layer) and `DataExportError`; `ReportService.snapshot()`; facade methods `export_all_json()` and `export_report_csv()` (FR-I3).
- File menu: **Export all data (JSON)** and **Export report (CSV)** for occupancy, outstanding balances, payment history and charges. A personal-data warning is shown first, and files go to the Git-ignored `exports/` folder by default.
- **Charts** tab in Reports (matplotlib, optional): plots by status and charges paid vs outstanding for each site, redrawn by the Observer.
- **Sortable tables:** click a column heading to sort; money and percentages sort by value.
- **154 automated tests** (12 new: 4 class, 4 component, 4 GUI), all passing.
- Mutation check for the new code: 4 deliberate bugs, all detected after one test was strengthened (M12).
- Design document v1.3 (§13), architecture class diagram v1.3, test report v1.2.

**Decisions**
- Import is not implemented (DD-12, YAGNI). Export only, because the brief makes both optional.
- matplotlib is optional: without it the program still starts and the Charts tab explains how to install it (R-24).
- `tempfile` is not an allowed module, so the export tests use their own folder (`tests/_test_output/`) and delete it afterwards.

**Problems solved**
- UT-72 at first missed file errors raised by `open()`, because the test path failed earlier, while creating the folder. A second case (the target is an existing folder) now covers it.

**Next (Sprint 6 – report)**
- Take screenshots of every screen on Windows. Write the 3000-word report (design, methodology, implementation, testing, evaluation). Tag `v1.0`.

### Sprint 5 review and retrospective
- **Goal met:** export, charts and sorting work, and the software is feature-complete.
- **Feedback after the review:** (1) change the look of the interface (colours light blue, green, black, beige and zinc; centred header; new button style); (2) the code is more complex than the brief needs and should be simplified without losing any required feature. Both were added to Sprint 6.
- The Sprint 5 work was not pushed on its own; it was pushed on 1 Dec together with the Sprint 6 changes.

---

## Sprint 6 – Simplify, restyle, release and report

### Tuesday 1 December 2026

**Done – new visual theme**
- Black header with the title centred and a green stripe, beige background, zinc tabs and table headings, flat light blue action buttons with navy text (the first version used a darker blue; changed to light blue on request), green confirm buttons and zinc secondary buttons (design document §14).
- `presentation/theme.py` now holds every colour and style (R-28); `main_window.py` only builds the layout.

**Done – simplified design (KISS, design document §15)**
- `PaymentPlan` is one class (1 = pay in full, 2–4 = instalments) instead of an abstract class with two subclasses.
- `ReceiptBuilder` removed: `PaymentService` builds the receipt text in one method.
- `ChargeRates` merged into `ChargeCalculator`; `PlotHolderFactory` is a simple if/else.
- Optional extras removed: JSON export, matplotlib charts and table sorting. **CSV export of reports is kept.** matplotlib is no longer needed.
- Long comments shortened. No required feature was removed and every GUI screen is the same.
- Test suite reduced from 155 to **70 focused tests** (25 class, 27 component, 7 application, 11 GUI), all passing. A test for BR-01 (unavailable plot) and BR-03 (unregistered holder) was added back so every business rule is still covered.
- Mutation check repeated on the simplified code: 14 deliberate bugs, 13 detected, 1 equivalent mutant (test report §5).
- Class diagrams updated (architecture v1.4, domain v1.2); requirements traceability now lists the final test IDs.

**Problems solved**
- With the new colours, the text of read-only comboboxes was drawn white on white when the field had focus (seen in a screenshot of the payment form). Fixed in the theme (R-30).

**Reflection**
- The simplification removed code that had been written only a few days earlier. In hindsight the Builder and the plan subclasses were not needed for this brief; designing for the actual requirements first (YAGNI) would have saved that work. The tests made the change safe: the same business rules passed before and after.

**Next**
- Screenshots of every screen on Windows for the report; report draft (3 Dec); final report, `v1.0` tag and submission zip (5 Dec).

### Monday 7 December 2026

**Done – new demo names**
- The starting data in `demo_data.py` now uses new sample people: site managers Ahmad (Riverside Allotments and Meadow Lane Plots) and Ahmad Hassan (Oakfield Community Gardens), and plot holders Bilal Ahmed, Usman Ali, Fatima Noor, Hamza Sheikh, Ayesha Siddiqui and Zain Malik. Sites, plots, allocations and payments are unchanged; Meadow Lane now has a site manager.
- Tests and documentation examples use the same names. The report screenshots were taken again with the new data.
