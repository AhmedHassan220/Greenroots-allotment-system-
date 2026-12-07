# GreenRoots Allotment Management System

An object-oriented Python application for **GreenRoots Community Association**. It manages allotment sites, plots, plot holders, allocations, maintenance charges, payments and site announcements, replacing the association's spreadsheets and paper records.

> **Module:** CPS7002 Software Design and Development – Assessment 2
> **Author:** Ahmed Hassan
> **Status:** 🟢 Software complete: Tkinter GUI (black/beige/light blue/green/zinc theme), CSV export of reports and 70 automated tests passing. Sprint 6 in progress: report and release.

---

## Features

| Area | Capabilities |
|---|---|
| Allotment sites | Create, view, update and remove sites. Assign a site manager. Record shared facilities. |
| Plots | Manage plots per site with size, location and occupancy status |
| Plot holders | Standard and concessionary members with contact details |
| Allocations | Allocate, modify and end allocations, with rules that prevent invalid allocations |
| Charges | Automatic annual charge with a breakdown (plot rent, facilities levy, concession) |
| Payments | One-off and instalment payments, simulated processing, receipts |
| Reporting | Occupancy, outstanding balances, payment history, charges, site summaries |
| Export | Optional CSV export of reports, only when the user asks |
| Announcements | Site notices for maintenance, events and closures |

## Architecture

The system follows a **layered (3-tier) architecture**:

```
Presentation layer (Tkinter)  →  Business logic layer (services, facade, rules)  →  Data access layer (in-memory repositories)
                       ↘ shared domain models (Site, Plot, PlotHolder, Allocation, Charge, Payment …) ↙
```

All data is stored as objects in **in-memory Python collections** (no database), as the brief requires.

## Project Structure

```
greenroots-allotment-system/
├── main.py                    # application entry point (opens the GUI)
├── console_demo.py            # console demonstration of the business layer
├── greenroots/
│   ├── app_factory.py         # composition root: wires repositories -> services -> facade
│   ├── demo_data.py           # fictitious demonstration data
│   ├── common/                # errors, validators, money helpers (used by every layer)
│   ├── models/                # domain classes
│   ├── data_access/           # in-memory repositories, ID generator, optional CSV exporter
│   ├── business/              # services, facade, factory, observer, charge rules
│   └── presentation/          # Tkinter GUI: main window, theme, BaseView, one view per tab, shared widgets
├── tests/
│   ├── unit/                  # class-level tests
│   ├── component/             # service + repository tests
│   ├── application/           # end-to-end scenarios
│   └── gui/                   # Tkinter screens driven from code
└── docs/
    ├── requirements/          # requirements analysis
    ├── planning/              # project plan, risk register, progress log
    ├── design/                # design document
    ├── diagrams/              # UML diagrams (draw.io + PNG)
    ├── testing/               # test report, defect log, test catalogue
    └── report/                # assessment report
```

## Requirements

- Python **3.12+**
- Standard library only: `tkinter`, `unittest`, `enum`, `csv`, `os`, `math`, `random` (plus `abc` and `datetime`)
- Optional: `pytest` (see `requirements.txt`)

## Running the Application

```bash
python main.py
```
This opens the **Tkinter GUI** with fictitious demonstration data (3 sites, 12 plots, 6 plot holders, payments and announcements), so every screen has something to show. All data is kept in memory and is lost when the window closes.

| Tab | What you can do |
|---|---|
| Sites & Plots | Sites, plots (with status filter), shared facilities and site managers |
| Plot Holders | Register standard or concessionary members, search, edit, remove, view details |
| Allocations | Allocate a plot (the annual charge is created and shown), change date, transfer, end |
| Charges & Payments | Charge breakdowns, payment plans (1–4 payments), take payments, view receipts |
| Reports | Overview, occupancy, outstanding balances, payment history, charges, site summary |
| Announcements | Publish, edit and remove site notices, filter by site and category |

Invalid input or a broken business rule (for example allocating an occupied plot) is never a crash: a message explains what to change.

**Export:** File → *Export report (CSV)*. A personal-data warning is shown first, and files are saved in `exports/` by default (ignored by Git). CSV files open in Excel.

To see the business layer working without the GUI, run the console demonstration:

```bash
python console_demo.py
```

## Running the Tests

```bash
python -m unittest discover -s tests -t . -v
# or
pytest -v
```
70 tests: 25 class (unit), 27 component, 7 application and 11 GUI tests. The GUI tests open hidden windows; on a computer without a display they are skipped. Results, the defect log and the full test catalogue are in [`docs/testing/test_report.md`](docs/testing/test_report.md).

## Development Process

- **Methodology:** Agile (Scrum adapted for a solo developer). See [`docs/planning/project_plan.md`](docs/planning/project_plan.md).
- **Branching:** GitHub Flow. Work is done on `feature/*`, `fix/*` and `docs/*` branches and merged into `main`.
- **Commits:** Conventional Commits, e.g. `feat(allocation): prevent allocating an occupied plot`.
- **Progress:** daily log in [`docs/planning/progress_log.md`](docs/planning/progress_log.md).

## Documentation

| Document | Location |
|---|---|
| Requirements analysis | [`docs/requirements/requirements_analysis.md`](docs/requirements/requirements_analysis.md) |
| Project plan | [`docs/planning/project_plan.md`](docs/planning/project_plan.md) |
| Risk register | [`docs/planning/risk_register.md`](docs/planning/risk_register.md) |
| Progress log | [`docs/planning/progress_log.md`](docs/planning/progress_log.md) |
| Design document | [`docs/design/design_document.md`](docs/design/design_document.md) |
| Test report | [`docs/testing/test_report.md`](docs/testing/test_report.md) |
| UML diagrams (draw.io + PNG) | [`docs/diagrams/`](docs/diagrams/README.md) |

## Design Overview

![Layered architecture class diagram](docs/diagrams/class_diagram_architecture.png)
