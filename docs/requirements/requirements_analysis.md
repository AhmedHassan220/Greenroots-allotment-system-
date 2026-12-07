# Requirements Analysis – GreenRoots Allotment Management System

| Item | Detail |
|---|---|
| Module | CPS7002 Software Design and Development – Assessment 2 |
| Document version | 1.3 (Sprint 6 – traceability updated to the simplified design) |
| Date | 23 Nov 2026 (v1.0), 24 Nov 2026 (v1.1), 25 Nov 2026 (v1.2), 1 Dec 2026 (v1.3) |
| Status | Baseline, to be refined in later sprints |

---

## 1. Purpose and Scope

GreenRoots Community Association runs several community allotment sites. It currently manages sites, plot holders, maintenance charges and payments with spreadsheets and paper records. That approach makes errors likely: two people can be given the same plot, balances get out of date and information is spread across files.

This project delivers a **desktop application written in Python** that replaces those records with an **object-oriented system**. The system manages:

- allotment sites, plots and shared facilities
- plot holders (standard and concessionary members)
- plot allocations
- maintenance charges, payments, instalments and receipts
- site announcements
- management reports for site managers

**Out of scope:** real banking or payment-gateway integration, a database, user log-in and authentication, online or multi-user access, and email or SMS notifications.

---

## 2. Stakeholders and Actors

| Stakeholder / Actor | Type | Role in the system |
|---|---|---|
| **Administrator** (association office staff) | Primary actor | Manages sites, plots, plot holders, allocations, charges and payments. Generates receipts. |
| **Site Manager** | Primary actor | Oversees one or more sites. Views occupancy, balances and reports. Publishes announcements. |
| **Plot Holder** | Data subject (not a system user) | Rents plots and pays charges. Their personal data is held, but they do not operate the system. |
| **GreenRoots Association** | Business owner | Needs accurate records, fair charging and visibility of outstanding income. |

**Design decision:** the Administrator inherits every Site Manager capability (actor generalisation in the use case diagram). The office administrator in practice also performs oversight tasks.

---

## 3. Functional Requirements

The requirement letters (a)–(i) follow the order of the sections in the assessment brief.

### (a) Allotment Sites
| ID | Requirement |
|---|---|
| FR-A1 | Create a site with a unique site ID, name, location (address/postcode) and description. |
| FR-A2 | View, search, update and remove sites. |
| FR-A3 | Assign a designated site manager to each site. |
| FR-A4 | Record shared facilities for a site (e.g. water supply, tool shed, composting area, toilets). |
| FR-A5 | A site contains many plots and many shared facilities (composition). |

### (b) Allotment Plots
| ID | Requirement |
|---|---|
| FR-B1 | Create a plot inside a site. Each plot ID must be **unique across the whole system**. |
| FR-B2 | Store plot size (m²), location within the site (e.g. "Row C, Plot 4") and occupancy status. |
| FR-B3 | Occupancy status is one of: *Available*, *Occupied*, *Unavailable* (e.g. under maintenance). |
| FR-B4 | View, update and remove plots. List plots by site and by status. |

### (c) Plot Holders
| ID | Requirement |
|---|---|
| FR-C1 | Register a plot holder with a unique ID, full name, email, phone number and address. |
| FR-C2 | Distinguish **standard** members from **concessionary** members (with a concession reason, e.g. senior citizen, student, low income). |
| FR-C3 | View, search, update and remove plot holders. |
| FR-C4 | A plot holder may hold one or more plots, subject to the allocation rules (BR-04). |

### (d) Plot Allocation and Membership
| ID | Requirement |
|---|---|
| FR-D1 | Allocate an available plot to a registered plot holder on a given allocation date. |
| FR-D2 | Store the allocation record: allocation ID, plot holder, plot, allocation date, status (Active/Ended). |
| FR-D3 | Modify an allocation (e.g. correct the allocation date or transfer it to another available plot). |
| FR-D4 | End (remove) an allocation. The plot becomes *Available* again and the history is kept. |
| FR-D5 | Reject invalid allocations (see Business Rules BR-01 to BR-05). |

### (e) Maintenance Charges
| ID | Requirement |
|---|---|
| FR-E1 | Calculate an annual maintenance charge for each active allocation. |
| FR-E2 | Base the charge on plot size, membership category and a shared facilities levy (rules in §6). |
| FR-E3 | Show a **charge breakdown** (plot rent, facilities levy, concession discount, total). |
| FR-E4 | Track amount due, amount paid, outstanding balance and payment status (*Unpaid*, *Part-paid*, *Paid*). |

### (f) Payments and Receipts
| ID | Requirement |
|---|---|
| FR-F1 | Record a payment against a charge with a unique transaction reference, date, amount and payment method (Cash, Card, Bank Transfer, Cheque). |
| FR-F2 | Support **one-off payments** and **instalment plans** (2–4 equal instalments). |
| FR-F3 | Simulate payment processing inside the application. No external banking integration. |
| FR-F4 | Update the amount paid, outstanding balance and status after a successful transaction. |
| FR-F5 | Generate a receipt or payment confirmation for each successful payment. |

### (g) Site Management and Reporting
| ID | Requirement |
|---|---|
| FR-G1 | Show the number of sites and plots (overall and per site). |
| FR-G2 | Show occupied and available plots. |
| FR-G3 | Show plot holder details and their allocations. |
| FR-G4 | Show maintenance charges and payment history. |
| FR-G5 | Show outstanding balances (per holder, per site, overall). |
| FR-G6 | Produce a summary report for an individual site. |

### (h) Site Communications and Announcements
| ID | Requirement |
|---|---|
| FR-H1 | Create announcements linked to a site, with title, description, category and publication date. |
| FR-H2 | Categories: Maintenance, Event, Facility Closure, General. |
| FR-H3 | View, update and remove announcements. List them by site, newest first. |

### (i) Maintainability and Scalability
| ID | Requirement |
|---|---|
| FR-I1 | Use an object-oriented, modular structure so that new sites, plots, holders and record types can be added without major structural changes. |
| FR-I2 | Represent all data as objects held in **in-memory Python collections** (lists, dictionaries, sets). |
| FR-I3 | Do not use a database or continuous file storage. Optional JSON/CSV import/export only when the user requests it. |
| FR-I4 | Provide a user interface built with **Tkinter** (or a structured menu-driven interface). |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Usability | Clear screens, consistent labels and meaningful error messages. No Python stack traces are shown to the user. |
| NFR-02 | Reliability | Invalid input and invalid operations must never crash the application. Custom exceptions are raised and handled. |
| NFR-03 | Maintainability | Layered architecture, high cohesion, low coupling, PEP 8 style, docstrings and type hints. |
| NFR-04 | Testability | Business logic is independent of the UI and testable with `unittest`/`pytest`. |
| NFR-05 | Accuracy | Money is stored as **integer pence** to avoid floating-point rounding errors. It is formatted as £ only for display. |
| NFR-06 | Performance | Operations on hundreds of records respond instantly (dictionary look-ups by ID are O(1)). |
| NFR-07 | Data protection | Only the personal data needed for the purpose is stored (data minimisation, UK GDPR). Nothing is persisted unless the user exports it. |
| NFR-08 | Portability | Runs on Python 3.12+ on Windows, macOS and Linux using only the libraries allowed by the brief. |

---

## 5. Business Rules

| ID | Rule |
|---|---|
| BR-01 | A plot that is *Occupied* or *Unavailable* cannot be allocated. |
| BR-02 | A plot can have at most **one active allocation** at a time. |
| BR-03 | Only registered plot holders can receive allocations. |
| BR-04 | A plot holder may hold at most **2 active plots** (standard) or **1 active plot** (concessionary). This keeps access fair while waiting lists exist. |
| BR-05 | An allocation date cannot be in the future by more than 30 days. |
| BR-06 | A site cannot be removed while it has occupied plots. |
| BR-07 | A plot cannot be removed while it has an active allocation. |
| BR-08 | A plot holder cannot be removed while they hold an active allocation or have an outstanding balance. |
| BR-09 | A payment amount must be greater than £0 and must equal the next amount due under the charge's payment plan: the full balance for a one-off payment, or the next instalment. It can therefore never exceed the outstanding balance. *(clarified in v1.2)* |
| BR-10 | An instalment plan has 2–4 instalments. The last instalment absorbs any rounding remainder in pence. The plan is fixed once the first payment is made. |
| BR-11 | IDs (site, plot, holder, allocation, transaction) are unique and generated by the system. |
| BR-12 | Required text fields (names, titles) cannot be empty. Emails and UK phone numbers must have a valid format. Site names and plot holder emails are unique. |
| BR-13 | An allocation cannot be ended with a date in the future, because the plot would be freed early and could be allocated twice. *(added in v1.2 after defect DEF-03)* |

---

## 6. Maintenance Charge Rules (implemented in Sprint 2–3 by `ChargeCalculator`)

| Component | Rule (draft) | Justification |
|---|---|---|
| Plot rent | **£0.40 per m² per year** | Fair: larger plots use more land and upkeep. |
| Shared facilities levy | **£15.00 flat per allocation per year** | Covers fixed shared costs (water, tool shed, paths) that every plot holder uses equally. |
| Concession discount | **50% off plot rent only** | Supports low-income, senior and student members. The levy is not discounted because shared running costs are the same for everyone. |

Example: a 250 m² plot held by a concessionary member costs (250 × £0.40 × 50%) + £15.00 = **£65.00** per year.

The rates are illustrative and held in one configurable place (`ChargeCalculator`). They can change without modifying the calculation code (Open/Closed Principle). Fractions of a penny are rounded half up.

---

## 7. Prioritisation (MoSCoW)

| Priority | Items | Reason |
|---|---|---|
| **Must** | (a) Sites, (b) Plots, (c) Plot holders, (d) Allocations, (e) Charges, (f) Payments & receipts, (i) Maintainability | Core business, required for Merit |
| **Should** | (g) Reporting, (h) Announcements | Required for Distinction; planned in Sprint 4 |
| **Could** | JSON/CSV export, matplotlib occupancy chart, search & filtering, demo seed data | Adds value and evidence if time allows |
| **Won't** (this release) | Log-in/roles security, database, real payment gateway, email notifications, multi-user access | Outside brief scope or explicitly forbidden |

---

## 8. Initial Product Backlog (User Stories)

| ID | User story | Req. | Sprint |
|---|---|---|---|
| US-01 | As an **administrator**, I want to add, edit and remove allotment sites so that the association's sites are recorded accurately. | a | 2 |
| US-02 | As an **administrator**, I want to record shared facilities for a site so that the levy and site information are clear. | a | 2 |
| US-03 | As an **administrator**, I want to add plots to a site with size and location so that every plot is tracked. | b | 2 |
| US-04 | As an **administrator**, I want to register standard and concessionary plot holders so that the correct charges apply. | c | 2 |
| US-05 | As an **administrator**, I want to allocate an available plot to a plot holder so that the plot is officially rented. | d | 2 |
| US-06 | As an **administrator**, I want the system to stop me allocating an occupied plot so that double bookings cannot happen. | d | 2 |
| US-07 | As an **administrator**, I want to modify or end an allocation so that records stay correct when circumstances change. | d | 2 |
| US-08 | As an **administrator**, I want charges calculated automatically with a breakdown so that billing is consistent and explainable. | e | 3 |
| US-09 | As an **administrator**, I want to record one-off and instalment payments so that balances are always up to date. | f | 3 |
| US-10 | As an **administrator**, I want a receipt generated after each payment so that the plot holder has proof of payment. | f | 3 |
| US-11 | As a **site manager**, I want to see occupied and available plots so that I can manage waiting lists. | g | 4 |
| US-12 | As a **site manager**, I want to see outstanding balances so that I can follow up unpaid charges. | g | 4 |
| US-13 | As a **site manager**, I want a summary report for my site so that I can oversee its activity. | g | 4 |
| US-14 | As a **site manager**, I want to publish announcements for my site so that plot holders know about events and closures. | h | 4 |
| US-15 | As an **administrator**, I want to export data to JSON/CSV on request so that I can keep a copy outside the application. | i | 5 |

**Acceptance criteria example (US-06):**
- *Given* plot P-0004 is Occupied, *when* the administrator allocates it to another holder, *then* the allocation is rejected with the message "Plot P-0004 is already occupied" and no records change.

---

## 9. Constraints (from the assessment brief)

- Python 3.12+, developed in PyCharm. Version control with Git and GitHub.
- Allowed modules: `csv`, `enum`, `json`, `matplotlib`, `os`, `pytest`, `random`, `tkinter`, `math`, `unittest`.
- Data held in memory only (lists, dictionaries, sets). No database.
- Diagrams in draw.io. Report in Word, exported to PDF (3,000 words).

---

## 10. Assumptions and Open Questions

| # | Item | Status |
|---|---|---|
| Q1 | `abc` and `datetime` are not in the brief's library list, but they appear in the module's own teaching material (Lecture 6, SDA3). | Confirming with the module tutor. Fallback: `NotImplementedError` and a custom date class. |
| Q2 | Policy on the use of generative AI tools. The section is listed in the brief's contents but missing from the document. | Confirming with the module tutor. |
| A1 | Single-user desktop application. No authentication required. | Assumed |
| A2 | Data is intentionally lost when the application closes, as the in-memory requirement demands. Demo data can be loaded on start-up. | Assumed |
| A3 | Currency is GBP. Charges are annual. | Assumed |

---

## 11. Traceability (updated in Sprint 6 with the final test IDs)

| Brief req. | Functional req. | Design classes (see [design document §8](../design/design_document.md)) | Tests ([test report](../testing/test_report.md)) |
|---|---|---|---|
| (a) | FR-A1–A5 | `AllotmentSite`, `Facility`, `SiteManager`, `SiteService` | CT-01, CT-03, CT-04, GT-06 |
| (b) | FR-B1–B4 | `Plot`, `PlotStatus`, `SiteService` | UT-11, UT-12, CT-02, GT-07 |
| (c) | FR-C1–C4 | `PlotHolder`, `StandardMember`, `ConcessionaryMember`, `PlotHolderFactory`, `PlotHolderService` | UT-08–UT-10, UT-21, CT-05, CT-06, AT-03 |
| (d) | FR-D1–D5 | `Allocation`, `AllocationService` | CT-07–CT-14, AT-05, AT-06, GT-08 |
| (e) | FR-E1–E4 | `MaintenanceCharge`, `ChargeBreakdown`, `ChargeCalculator`, `ChargeService` | UT-14, UT-17, UT-22, CT-15 |
| (f) | FR-F1–F5 | `Payment`, `PaymentPlan`, `PaymentProcessor`, `Receipt`, `PaymentService` | UT-15, UT-16, UT-18, UT-23, CT-16–CT-20, GT-09 |
| (g) | FR-G1–G6 | `ReportService`, `ReportsView` | CT-23–CT-25, AT-07, GT-10 |
| (h) | FR-H1–H3 | `Announcement`, `AnnouncementService`, `AnnouncementsView` | CT-21, CT-22, AT-04 |
| (i) | FR-I1–I4 | Layered packages, `InMemoryRepository`, `IdGenerator`, `DataExporter` (CSV export only, DD-12), `GreenRootsFacade` | UT-19, UT-24, UT-25, CT-26, CT-27, GT-11 |
