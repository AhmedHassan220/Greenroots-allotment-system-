# Design Document – GreenRoots Allotment Management System

| Item | Detail |
|---|---|
| Module | CPS7002 Software Design and Development – Assessment 2 |
| Version | 1.2 (Sprint 4 – presentation layer) |
| Date | 24 November 2026 (v1.0), 25 November 2026 (v1.1), 26 November 2026 (v1.2) |
| Inputs | [Requirements analysis](../requirements/requirements_analysis.md), [Project plan](../planning/project_plan.md) |
| Diagrams | [docs/diagrams](../diagrams/README.md) |

---

## 1. Purpose

This document turns the requirements into an **object-oriented design** that the implementation in Sprints 2–4 follows. It explains:
- the class structure
- how the objects relate to each other
- the design principles and patterns used
- the main design decisions and the reasons for them

## 2. Diagrams Produced

| # | Diagram | What it shows |
|---|---|---|
| D1 | [Use case diagram](../diagrams/use_case_diagram.png) | 2 actors, 14 primary use cases, 6 included/extending use cases |
| D2 | [Domain class diagram](../diagrams/class_diagram_domain.png) | 17 domain classes and 6 enumerations |
| D3 | [Architecture class diagram](../diagrams/class_diagram_architecture.png) | Layers, services, facade, factories, repositories |
| D4 | [Sequence diagram – Allocate Plot](../diagrams/sequence_allocate_plot.png) | Message flow and the error branch for invalid allocations |

---

## 3. Architecture

The system uses a **layered (3-tier) architecture**, as covered in the module's Software Architecture notes and the week 9 lab (SDA2).

| Layer | Package | Responsibility | May depend on |
|---|---|---|---|
| Presentation | `greenroots/presentation` | Tkinter windows and forms. Displays data and collects input. **No business rules.** | Business layer (through the facade only), models |
| Business logic | `greenroots/business` | Validation, business rules (BR-01 to BR-12), charge calculation, payments, reports | Data access layer, models |
| Data access | `greenroots/data_access` | Stores and retrieves objects in **in-memory** dictionaries. Optional user-initiated export. | Models |
| Domain models | `greenroots/models` | Entities and value objects shared by all layers | – |

**Dependency rule:** calls only go downwards. The data access layer never imports the business or presentation layers, and the presentation layer never touches repositories directly.

**Composition root:** `main.py` creates the repositories, then the services, then the facade, then the main window, passing each dependency through the constructor (dependency injection). This is the only place where concrete classes are connected.

---

## 4. Domain Model

### 4.1 Class responsibilities

| Class | Responsibility (single reason to change) |
|---|---|
| `Person` *(abstract)* | Common identity and contact details, validated in setters |
| `SiteManager` | A person who oversees one or more sites |
| `PlotHolder` *(abstract)* | A person who rents plots. Defines the membership-specific rules as abstract methods. |
| `StandardMember` / `ConcessionaryMember` | Membership rules: maximum active plots (2 / 1) and rent discount (0% / 50%) |
| `AllotmentSite` | Owns its plots and facilities. Creates plots (GRASP Creator). Reports its occupancy. |
| `Plot` | Knows its own size, location and status (GRASP Information Expert: `is_available()`) |
| `Facility` | A shared facility at a site |
| `Announcement` | A site notice with a title, description, category and publication date |
| `Allocation` | Links one plot holder to one plot from a start date. Keeps its history when ended. |
| `MaintenanceCharge` | The annual charge for an allocation: totals, payments made, outstanding balance and status |
| `ChargeBreakdown` *(value object)* | Plot rent, facilities levy and concession discount in pence |
| `PaymentPlan` *(abstract)*, `OneOffPlan`, `InstalmentPlan` | Payment arrangement: how the total is split into instalments |
| `Payment` | One transaction: reference, date, amount, method, instalment number |
| `Receipt` | Payment confirmation that can be rendered as text |

### 4.2 Relationships and why each type was chosen

| Relationship | Type | Justification |
|---|---|---|
| `AllotmentSite` ◆ `Plot` (1 to 0..*) | **Composition** | A plot cannot exist without its site. Removing a site removes its plots (guarded by BR-06). |
| `AllotmentSite` ◆ `Facility` (1 to 0..*) | **Composition** | Facilities belong to exactly one site. |
| `MaintenanceCharge` ◆ `ChargeBreakdown`, `PaymentPlan`, `Payment` | **Composition** | These have no meaning outside their charge. Payments are recorded against one charge. |
| `Allocation` → `PlotHolder`, `Plot` | **Association** | The allocation refers to, but does not own, the holder and the plot. Both exist before and after it. |
| `MaintenanceCharge` → `Allocation` | **Association** | A charge is raised for an allocation (one per charge year). |
| `AllotmentSite` — `SiteManager` (0..* to 0..1) | **Association** | Managers exist independently and can move between sites. |
| `AllotmentSite` — `Announcement` (1 to 0..*) | **Association** | Announcements are stored separately and reference the site by ID, so they can be listed and filtered on their own. |
| `Person` ◁ `PlotHolder`, `SiteManager` | **Inheritance** | They share identity and contact data and validation (DRY). They are true "is-a" relationships. |
| `PlotHolder` ◁ `StandardMember`, `ConcessionaryMember` | **Inheritance + polymorphism** | Membership rules differ by type. Services call `max_active_plots()` and `rent_discount_rate()` without checking the type. |
| `PaymentPlan` ◁ `OneOffPlan`, `InstalmentPlan` | **Inheritance (template method)** | The shared splitting algorithm is in the base class. Subclasses only supply `instalment_count()`. |
| `GreenRootsFacade` ◇ services | **Aggregation** | Services are created in `main.py` and injected. The facade uses them but does not create them. |

### 4.3 Encapsulation

- Attributes are private (stored with a leading underscore) and exposed through **read-only `@property` getters**.
- Changes go through methods that **validate** their input (e.g. `Plot.mark_occupied()` and `Person.update_contact()`). They raise `ValidationError` or a business-rule error instead of leaving an object in an invalid state.
- Collections inside objects (e.g. a site's plots) are returned as **copies** (`list(...)`), so callers cannot change internal state by accident.

---

## 5. Design Principles Applied

| Principle | Where it is applied |
|---|---|
| **S** – Single Responsibility | Each service handles one area (sites, holders, allocations, charges, payments, reports, announcements). `ChargeCalculator` only calculates. `ReceiptBuilder` only builds receipts. |
| **O** – Open/Closed | A new membership type (e.g. "Senior") is a new `PlotHolder` subclass, and a new payment arrangement is a new `PaymentPlan` subclass. Existing classes do not change. |
| **L** – Liskov Substitution | Any `PlotHolder` subclass works wherever a `PlotHolder` is expected. Each honours the contract (returns a valid limit and a discount between 0 and 1). |
| **I** – Interface Segregation | Small focused abstractions (`PaymentPlan`, `BaseView`, `Observable`) instead of one large interface. |
| **D** – Dependency Inversion | Services receive repositories, the ID generator and the calculator through their constructors. Tests can inject fresh in-memory objects. |
| **DRY** | One generic `InMemoryRepository`. One `validators` module. One `ChargeRates` object holds all tariff values. |
| **KISS / YAGNI** | No database, network, microservices or extra patterns. Every pattern below solves a concrete problem. |
| **Separation of concerns** | Presentation, business rules and data access are in separate packages. |
| **GRASP** | Information Expert (`Plot.is_available()`, `MaintenanceCharge.outstanding_pence()`), Creator (`AllotmentSite.add_plot()`), Controller (facade), Pure Fabrication (repositories, `IdGenerator`), Low Coupling / High Cohesion (layers) |

---

## 6. Design Patterns

### 6.1 Patterns used

| Pattern | Category | Classes | Problem it solves |
|---|---|---|---|
| **Facade** | Structural | `GreenRootsFacade` | The UI needs one simple entry point instead of knowing seven services. It reduces coupling between the presentation and business layers. |
| **Factory** | Creational | `PlotHolderFactory` | Creating the correct member subclass from a membership type keeps creation logic in one place, not spread across the UI and services. |
| **Observer** | Behavioural | `Observable`, `BaseView.update()` | Screens must refresh when data changes. The facade notifies subscribed views, so the views never poll. |
| **Builder** | Creational | `ReceiptBuilder` | A receipt combines payment, charge and holder details. Building it step by step keeps the construction readable. |
| **Template Method** | Behavioural | `PaymentPlan.instalment_amounts()` | The splitting algorithm (including the remainder rule BR-10) is written once. Subclasses vary only the count. |
| **Strategy (via polymorphism)** | Behavioural | `PlotHolder` subclasses used by `ChargeCalculator` | Different membership categories are charged differently without `if/else` chains on the type. |

### 6.2 Patterns considered and rejected

| Pattern | Reason for rejecting |
|---|---|
| **Singleton** (for `ChargeRates`) | It would introduce hidden global state and make unit tests depend on each other. Injecting a plain `ChargeRates` object gives the same "single source of truth" and is testable. |
| Abstract Factory | There are no families of related products to create. |
| Prototype | Objects are cheap to construct. Copying adds risk of shared mutable state. |
| Decorator (add-on charges) | Not needed for the current charge rules (YAGNI). It is noted as a future extension in case optional extras (e.g. a shed rental) are introduced. |
| Composite | Sites and plots form a fixed two-level structure, not a recursive tree. |
| MVVM / MVC as the main architecture | The layered architecture already separates concerns. A ViewModel layer adds complexity Tkinter does not need. |

---

## 7. Key Design Decisions

| ID | Decision | Alternatives considered | Reason |
|---|---|---|---|
| DD-01 | Store money as **integer pence** | `float`; `decimal` (not in the allowed library list) | Avoids rounding errors such as 0.1 + 0.2 ≠ 0.3. Only uses allowed modules. |
| DD-02 | **System-generated IDs** with prefixes (`S-0001` site, `P-0001` plot, `H-0001` holder, `M-0001` manager, `F-0001` facility, `AL-0001` allocation, `CH-0001` charge, `TXN-000001` payment, `RC-0001` receipt, `AN-0001` announcement) | User-typed IDs | Guarantees uniqueness (BR-11), avoids typing errors and makes each record type obvious |
| DD-03 | `AllotmentSite` **owns its plots** (aggregate root). A plot is found through `SiteService.get_plot()`. | A separate plot repository | Matches the composition in the brief ("each site contains multiple plots"). Avoids keeping the same plot in two collections. |
| DD-04 | Ending an allocation sets its status to **ENDED** rather than deleting it | Delete the record | Keeps the allocation and payment history for reports (FR-G3, FR-G4) |
| DD-05 | An annual **charge is created when a plot is allocated** | Manual charge creation | Ensures every allocation is billed. Fewer steps for the administrator. |
| DD-06 | **Custom exception hierarchy** (`GreenRootsError` and its subclasses) | Returning `(success, message)` tuples, as in the lab example | Errors cannot be silently ignored. The UI catches one base class and shows a friendly message (NFR-01, NFR-02). |
| DD-07 | `abc` and `datetime` will be used for abstract classes and dates | `NotImplementedError` and a custom date class | Both appear in the module's own teaching material. **Awaiting tutor confirmation** (risk R3). The fallback is documented. |
| DD-08 | Announcements reference the site by `site_id` | Store them inside `AllotmentSite` | They can be listed and filtered across all sites for reports without loading every site. |

---

## 8. Traceability: Requirements → Design

| Brief req. | Functional req. | Main classes | Use cases (D1) |
|---|---|---|---|
| (a) Sites | FR-A1–A5 | `AllotmentSite`, `Facility`, `SiteManager`, `SiteService` | Manage Allotment Sites & Site Manager, Manage Shared Facilities |
| (b) Plots | FR-B1–B4 | `Plot`, `PlotStatus`, `AllotmentSite`, `SiteService` | Manage Plots |
| (c) Plot holders | FR-C1–C4 | `PlotHolder`, `StandardMember`, `ConcessionaryMember`, `PlotHolderFactory`, `PlotHolderService` | Manage Plot Holders |
| (d) Allocation | FR-D1–D5 | `Allocation`, `AllocationService`, `AllocationStatus` | Allocate Plot, Modify or End Allocation, Validate Allocation Rules |
| (e) Charges | FR-E1–E4 | `MaintenanceCharge`, `ChargeBreakdown`, `ChargeCalculator`, `ChargeRates`, `ChargeService` | Calculate Maintenance Charge |
| (f) Payments | FR-F1–F5 | `Payment`, `PaymentPlan` (+ subclasses), `PaymentProcessor`, `Receipt`, `ReceiptBuilder`, `PaymentService` | Record Payment, Set Up Instalment Plan, Generate Receipt |
| (g) Reporting | FR-G1–G6 | `ReportService`, `ReportsView` | View Occupancy, Balances, Payment History, Site Summary |
| (h) Announcements | FR-H1–H3 | `Announcement`, `AnnouncementCategory`, `AnnouncementService` | Manage Announcements |
| (i) Maintainability | FR-I1–I4 | Layers, `InMemoryRepository`, `IdGenerator`, `DataExporter`, `GreenRootsFacade` | Export / Import Data |

---

## 9. Data Protection by Design

- **Data minimisation:** only the name, email, phone and address needed to manage a plot and contact the holder are stored.
- **No persistence:** data lives in memory only (brief requirement). Nothing is written to disk unless the user exports it.
- **Exports are excluded from Git** (`exports/` in `.gitignore`), so personal data is never committed.
- **Test data is fictitious.** No real personal data is used in development or tests.

---

## 10. Implementation Order (next sprints)

1. **Sprint 2:** `models` → `data_access` → `SiteService`, `PlotHolderService`, `AllocationService`, with unit tests written alongside the code.
2. **Sprint 3:** `ChargeCalculator`, `ChargeService`, `PaymentPlan` classes, `PaymentService`, `ReceiptBuilder`.
3. **Sprint 4:** `ReportService`, `AnnouncementService`, `GreenRootsFacade`, the Tkinter views and the Observer wiring.

Any change to this design during implementation is recorded in the progress log and the design is updated (iterative refinement).

---

## 11. Design Refinements During Implementation (Sprint 2–3)

The class diagrams were updated to **v1.1** to match the code. These changes came from building and testing the design:

| ID | Refinement | Reason |
|---|---|---|
| R-01 | `errors` and `validators` moved from the business layer to a new **`greenroots/common`** package, together with a `money` module | Domain models also validate their input. Importing from `business` would have created a circular dependency (models → business → models). `common` depends on nothing, so every layer can use it. |
| R-02 | **`app_factory.build_application()`** added as the composition root | `main.py`, the tests and the future GUI all need the same wiring. One function avoids repeating it (DRY) and lets tests inject a fixed clock and a simulated processor. |
| R-03 | Services receive a **`today_provider`** function instead of calling `date.today()` directly | Date rules (BR-05, BR-13, payment dates) became testable on any day (Dependency Inversion). |
| R-04 | `MaintenanceCharge.check_payment_amount()` added; a payment must equal the plan's next amount due | It makes the "one-off vs instalments" arrangement meaningful (BR-09 clarified). The check runs **before** the simulated processor is called, so a rejected payment never uses a transaction reference. |
| R-05 | `round_half_up()` used for pence instead of `round()` | Python's `round()` uses banker's rounding (2.5 → 2), which is unexpected on a bill. |
| R-06 | `GreenRootsFacade.allocate_plot()` undoes the allocation if the charge cannot be created | Atomicity: the system is never left with an allocation that has no charge (tested by AT-07). |
| R-07 | The facade coordinates cross-service rules: BR-08 (holder removal), deleting an allocation with its unpaid charge, and the cascade of announcements when a site is removed | GRASP Controller: these rules need information from several services, so no single service is the expert. |
| R-08 | `PaymentProcessor` simulates declines with an injectable `random.Random` and `decline_rate` (default 0). Cash and cheques are always accepted. | FR-F3 requires simulated processing. An injectable random source keeps tests deterministic. |
| R-09 | `require_text(..., multiline=True)` for descriptions | Fix for defect DEF-01 (see the [test report](../testing/test_report.md)). |

### Additional design decisions

| ID | Decision | Reason |
|---|---|---|
| DD-09 | Rules are enforced in **both** the model and the service (e.g. `Plot.mark_occupied()` and `AllocationService.allocate()` both block occupied plots) | Defence in depth: the mutation check showed the model still protects the rule if a service check is removed. |
| DD-10 | Ended allocations remain the holder's responsibility for unpaid charges; a holder with debt cannot be removed (BR-08) | Debts must not disappear with records. |
| DD-11 | Limitation accepted: a transferred allocation keeps its original charge (it is not recalculated for the new plot size) | KISS for this release. It is recorded as a future improvement for the evaluation. |

---

## 12. Presentation Layer Design (Sprint 4)

The Tkinter interface is one main window with a tab for each area of the brief. Every screen is a subclass of the abstract `BaseView` and talks **only** to `GreenRootsFacade`, so the dependency rule of §3 holds: no view imports a service or a repository, and no view contains a business rule. When the facade refuses a request it raises a `GreenRootsError`, and the view shows the message.

### 12.1 Screens and requirements

| Tab (class) | Brief req. | What the user can do | Main facade calls |
|---|---|---|---|
| Sites & Plots (`SitesView`) | (a), (b) | Add, edit and remove sites; assign a manager; add, edit, take out of use and remove plots; filter plots by status; manage facilities and site managers | `add_site`, `assign_site_manager`, `add_plot`, `set_plot_available`, `add_facility`, `occupancy_report` |
| Plot Holders (`PlotHoldersView`) | (c) | Register standard or concessionary members; search and filter; edit; remove; view a holder's details and allocations | `register_plot_holder`, `search_plot_holders`, `remove_plot_holder`, `plot_holder_report` |
| Allocations (`AllocationsView`) | (d) | Allocate an available plot (the new charge is shown), change the start date, transfer, end, or delete a mistaken allocation | `allocate_plot`, `change_allocation_date`, `transfer_allocation`, `end_allocation`, `delete_allocation` |
| Charges & Payments (`PaymentsView`) | (e), (f) | See every charge and its breakdown; choose a payment plan; take a payment (pre-filled with the amount due); view receipts | `set_payment_plan`, `record_payment`, `receipt_for_transaction` |
| Reports (`ReportsView`) | (g) | Overview figures, occupancy, outstanding balances, payment history, charges and a site summary, with site or holder filters | `system_overview`, `occupancy_report`, `outstanding_balances`, `payment_history`, `charges_report`, `site_summary` |
| Announcements (`AnnouncementsView`) | (h) | Publish, edit and remove notices; filter by site and category; read the full text | `publish_announcement`, `update_announcement`, `remove_announcement` |

A status bar under the tabs always shows the headline figures (sites, plots, occupancy, plot holders, money outstanding).

### 12.2 Design decisions for the GUI

| ID | Decision | Reason |
|---|---|---|
| R-10 | `BaseView` **wraps** a `ttk.Frame` (composition) instead of inheriting from it | Every Tk widget already has an `update()` method. The Observer's `update(event)` would hide it and could break Tk. Composition avoids the name clash. |
| R-11 | The `BaseView` constructor is a **Template Method**: create the frame → `build()` → subscribe to the facade → `refresh()` | Every screen is set up the same way and only fills in two hooks (DRY, Open/Closed). |
| R-12 | **Observer:** each view lists the facade events it cares about (`events`) and refreshes itself when one arrives. The status bar subscribes a plain function. | Screens are always up to date without polling, and a change on one tab (e.g. a payment) appears on every other tab. `Observable` accepts any callable, so the subject does not know its observers' classes (loose coupling). |
| R-13 | One reusable **`FormDialog`** built from `Field` descriptions; if the facade raises an error, the message is shown and the form **stays open** | All 19 forms share one class (DRY). Users correct a mistake without retyping everything (NFR-01). |
| R-14 | `run_action()` in `BaseView` catches `GreenRootsError` for actions without a form; `MainWindow` also sets `report_callback_exception` | Business errors become friendly messages, and any unexpected error is shown in a message box instead of a stack trace (NFR-01, NFR-02). |
| R-15 | The facade gained `today()`, `receipt_for_transaction()` and `get_announcement()` | Views may only use the facade, so missing queries were added there. `today()` uses the same injected clock as the services, so default dates in forms agree with the rules, also in tests. |
| R-16 | Combobox entries start with the record ID (`"H-0001  Amira Khan"`); options that are not records are written in brackets (`"(none)"`, `"(all sites)"`) | The ID is read back without searching by name, which would fail for two people with the same name. The bracket rule fixed defect DEF-04. |
| R-17 | The `ttk` "clam" theme with one green accent colour | It looks the same on Windows, macOS and Linux, so the screenshots in the report match what the marker sees. |
| R-18 | `main.py` now opens the GUI with the demonstration data; the console demonstration moved to `console_demo.py` | The GUI is the main interface (FR-I4). The console script still shows the business layer working without any GUI. |

### 12.3 Limitations recorded for the evaluation

- Tables cannot yet be sorted by clicking a column heading.
- Dates are typed as `YYYY-MM-DD`. The standard library has no date-picker widget, and the brief limits the libraries that may be used. The hint under each date field shows the format, and invalid dates are rejected with a clear message.
- Optional features planned for Sprint 5: JSON/CSV export (user-initiated, FR-I3) and a matplotlib occupancy chart.
