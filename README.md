# GreenRoots Allotment Management System

An object-oriented Python application for **GreenRoots Community Association**. It manages allotment sites, plots, plot holders, allocations, maintenance charges, payments and site announcements, replacing the association's spreadsheets and paper records.

> **Module:** CPS7002 Software Design and Development – Assessment 2
> **Author:** Ahmed Hassan
> **Status:** 🟡 Sprints 2–3 complete. The backend is fully implemented and tested (124 automated tests passing). Next: the Tkinter GUI (Sprint 4).

---

## Features (planned)

| Area | Capabilities |
|---|---|
| Allotment sites | Create, view, update and remove sites. Assign a site manager. Record shared facilities. |
| Plots | Manage plots per site with size, location and occupancy status |
| Plot holders | Standard and concessionary members with contact details |
| Allocations | Allocate, modify and end allocations, with rules that prevent invalid allocations |
| Charges | Automatic annual charge with a breakdown (plot rent, facilities levy, concession) |
| Payments | One-off and instalment payments, simulated processing, receipts |
| Reporting | Occupancy, outstanding balances, payment history, site summaries |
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
├── main.py                    # application entry point
├── greenroots/
│   ├── app_factory.py         # composition root: wires repositories -> services -> facade
│   ├── demo_data.py           # fictitious demonstration data
│   ├── common/                # errors, validators, money helpers (used by every layer)
│   ├── models/                # domain classes
│   ├── data_access/           # in-memory repositories and ID generator
│   ├── business/              # services, facade, factory, builder, observer, charge rules
│   └── presentation/          # Tkinter user interface (Sprint 4)
├── tests/
│   ├── unit/                  # class-level tests
│   ├── component/             # service + repository tests
│   └── application/           # end-to-end scenarios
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
- Standard library: `tkinter`, `unittest`, `enum`, `json`, `csv`, `os`, `math`, `random`
- Optional: `pytest`, `matplotlib` (see `requirements.txt`)

## Running the Application

```bash
python main.py
```
Until the GUI is added in Sprint 4, `main.py` runs a **console demonstration**. It loads fictitious demo data and prints system and site summaries and outstanding balances. It also shows a rejected double allocation and a receipt.

## Running the Tests

```bash
python -m unittest discover -s tests -t . -v
# or
pytest -v
```
Results, the defect log and the full test catalogue are in [`docs/testing/test_report.md`](docs/testing/test_report.md).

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
