# GreenRoots Allotment Management System

An object-oriented Python application for **GreenRoots Community Association**. It manages allotment sites, plots, plot holders, allocations, maintenance charges, payments and site announcements, replacing the association's spreadsheets and paper records.

> **Module:** CPS7002 Software Design and Development – Assessment 2
> **Author:** Ahmed Hassan
> **Status:** 🟡 Sprint 1 – Design complete (UML diagrams and design document). Implementation starts in Sprint 2.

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
│   ├── models/                # domain classes
│   ├── data_access/           # in-memory repositories
│   ├── business/              # services, facade, factories, rules
│   └── presentation/          # Tkinter user interface
├── tests/
│   ├── unit/                  # class-level tests
│   ├── component/             # service + repository tests
│   └── application/           # end-to-end scenarios
└── docs/
    ├── requirements/          # requirements analysis
    ├── planning/              # project plan, risk register, progress log
    ├── diagrams/              # UML diagrams (draw.io)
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

## Running the Tests

```bash
python -m unittest discover -s tests -v
# or
pytest -v
```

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
| UML diagrams (draw.io + PNG) | [`docs/diagrams/`](docs/diagrams/README.md) |

## Design Overview

![Layered architecture class diagram](docs/diagrams/class_diagram_architecture.png)
