# Project Plan – GreenRoots Allotment Management System

| Item | Detail |
|---|---|
| Module | CPS7002 Software Design and Development – Assessment 2 |
| Plan version | 1.0 (Sprint 0) |
| Start date | 23 November 2026 |
| Submission deadline | 11 December 2026 |

---

## 1. Development Methodology

### 1.1 Options considered

| Rank | Methodology | Strengths | Weaknesses for this project | Decision |
|---|---|---|---|---|
| 1 | **Agile – Scrum adapted for a solo developer** | Short time-boxed sprints, a prioritised backlog, working software at the end of each sprint, built-in review and reflection | Scrum roles and ceremonies assume a team, so they need adapting | ✅ **Selected** |
| 2 | Kanban | Continuous flow, very lightweight, a visual board | No sprint boundaries, so iterations and milestones are harder to show | Used only as the task board inside each sprint |
| 3 | Waterfall | A clear sequence, good when requirements are fixed | Testing comes late and changes are costly. It conflicts with the brief's emphasis on iterative development. | ❌ Rejected |

### 1.2 Why Agile (Scrum-lite)

- The brief asks for **incremental implementation, testing and correction of defects**. Sprints produce exactly that evidence.
- Requirements contain open points (Q1, Q2 in the requirements analysis, plus the charge rules). Agile lets them be refined sprint by sprint instead of being frozen up front.
- Each sprint ends with tested, working software and a Git merge, so progress is visible on GitHub.

### 1.3 How Scrum is adapted for one developer

| Scrum element | Adaptation |
|---|---|
| Product Owner | The assessment brief and module tutor define and prioritise requirements |
| Product Backlog | User stories US-01 to US-15 (requirements analysis §8), tracked as GitHub Issues |
| Sprint | 1–3 days, each ending with merged, tested code |
| Daily stand-up | A short entry in `docs/planning/progress_log.md` (done / next / blockers) |
| Sprint review & retrospective | Written at the end of each sprint in the progress log |
| Task board | GitHub Projects board (To do → In progress → Done) |

---

## 2. Architecture Approach

### 2.1 Selected architecture: Layered (3-tier) with domain models and Observer

```
┌────────────────────────────────────────────────────┐
│ PRESENTATION LAYER  (greenroots/presentation)      │  Tkinter windows and forms
│  - shows data, collects input, no business rules   │  (Observer: views refresh on change)
└───────────────────────┬────────────────────────────┘
                        │ calls
┌───────────────────────▼────────────────────────────┐
│ BUSINESS LOGIC LAYER  (greenroots/business)        │  Facade + services + rules
│  - validation, allocation rules, charge            │  Factory, Builder, Strategy
│    calculation, payments, reporting                │
└───────────────────────┬────────────────────────────┘
                        │ calls
┌───────────────────────▼────────────────────────────┐
│ DATA ACCESS LAYER  (greenroots/data_access)        │  In-memory repositories
│  - stores and retrieves objects in dicts/lists     │  (no database, as required)
└────────────────────────────────────────────────────┘
        DOMAIN MODELS (greenroots/models) are shared by all layers:
        Site, Plot, Facility, PlotHolder (+ subclasses), Allocation,
        Charge, Payment, InstalmentPlan, Receipt, Announcement
```

### 2.2 Why this architecture

| Option | Decision | Reason |
|---|---|---|
| **Layered (3-tier)** | ✅ Selected | Separates presentation, business rules and data access (separation of concerns). The in-memory data access layer matches the brief's no-database rule. Each layer can be tested on its own. |
| MVC | Partly used | Its ideas are used inside the presentation layer (views plus a facade acting as controller). Pure MVC tends to put business rules into controllers. |
| MVVM | ❌ Rejected | Adds a ViewModel layer that Tkinter does not need (KISS). |
| Event-driven / Microservices / Client-server | ❌ Rejected | Single-user desktop application with no network or deployment needs. These would add complexity with no benefit (KISS, YAGNI). |

### 2.3 Design principles to be applied

| Principle | Planned application |
|---|---|
| Single Responsibility | Models hold data and their own rules. Services coordinate. Repositories store. `ReceiptBuilder` only builds receipts. |
| Open/Closed | New membership types or charge rules are added as new classes, without editing existing ones. |
| Liskov Substitution | `StandardMember` and `ConcessionaryMember` can be used anywhere a `PlotHolder` is expected. |
| Interface Segregation | Small, focused base classes rather than one large interface. |
| Dependency Inversion | Services receive repositories through their constructors (dependency injection). This makes testing easy. |
| DRY | One generic in-memory repository and one validation module are reused everywhere. |
| KISS / YAGNI | Only patterns that solve a real problem in this system are used. |
| GRASP | Information Expert (`Plot.is_available()`), Creator (`Site` creates its `Plot`s), Pure Fabrication (repositories). |

### 2.4 Design patterns planned

| Pattern | Where | Problem it solves |
|---|---|---|
| **Facade** | `GreenRootsFacade` | The UI uses one simple interface instead of six services. |
| **Factory** | `PlotHolderFactory` | Creates the correct member subclass from a membership type. |
| **Strategy** (via polymorphism) | Charge calculation rules | Different membership categories are charged differently without `if/else` chains. |
| **Builder** | `ReceiptBuilder`, site summary report | Builds a multi-part receipt or report step by step. |
| **Observer** | Business layer → Tkinter views | Screens refresh automatically when data changes. |

---

## 3. Sprint Plan and Timeline

| Sprint | Dates | Goal | Main deliverables | Git branch |
|---|---|---|---|---|
| **0 – Inception** | 23 Nov | Understand and plan | Requirements analysis, project plan, risk register, repository and project skeleton | `main` |
| **1 – Design** | 24 Nov | Design the system | Use case diagram, class diagram, sequence diagram (draw.io) | `docs/uml-design` |
| **2 – Core domain** | 25–26 Nov | Sites, plots, holders, allocations | Models, in-memory repositories, services, allocation rules + unit tests | `feature/core-domain`, `feature/allocation` |
| **3 – Finance** | 27 Nov | Charges and payments | Charge calculator, payments, instalments, receipts + tests | `feature/charges-payments` |
| **4 – Management & UI** | 28–30 Nov | Reporting, announcements, interface | Report service, announcements, Tkinter UI with Observer | `feature/reporting`, `feature/ui` |
| **5 – Hardening** | 1–2 Dec | Quality | Component and application tests, defect fixes, refactoring, optional JSON/CSV export | `test/integration`, `fix/*`, `refactor/*` |
| **6 – Release & report** | 4–6 Dec | Submission | Final report, screenshots, evaluation, PDF, zip, `v1.0` release tag | `docs/report` |
| Buffer | 7–10 Dec | Contingency | Reserved for risks R2/R12 | – |
| **Deadline** | **11 Dec** | Submit on Moodle | PDF report + zip of artefact | – |

### Re-plan (25 November 2026)
Because of limited availability later in the week, Sprints 2 and 3 were completed together on 25 Nov. The backend (all models, services, the facade and 124 tests) was finished early. The remaining sprints are unchanged in scope:

| Sprint | New dates | Goal |
|---|---|---|
| 4 – Management & UI | 26 Nov ✅ | Tkinter interface with Observer wiring (done 26 Nov) |
| 5 – Hardening | 27 Nov ✅ | Optional export, charts, sortable tables, more tests (done 27 Nov) |
| 6 – Simplify & theme | 1 Dec ✅ | New visual theme; design simplified (KISS), CSV export kept, focused test suite |
| 6 – Release & report | 4–6 Dec | Report, evaluation, PDF, zip, `v1.0` tag |

This is an Agile response to a change in circumstances: the scope is kept, and the order of work is adjusted.

Development spans **at least 14 calendar days** with commits pushed at the end of every sprint. This meets the requirement of more than 9 days and more than 5 commit-and-push sessions.

---

## 4. Version Control Strategy (Git and GitHub)

- **Branching model:** GitHub Flow. `main` always contains working, tested code. Each sprint's work is done on a short-lived branch and merged back with `--no-ff`, so every merge is visible in the history.
- **Branch names:** `feature/<name>`, `fix/<name>`, `test/<name>`, `refactor/<name>`, `docs/<name>`.
- **Commit messages:** [Conventional Commits](https://www.conventionalcommits.org/) style, for example `feat(allocation): prevent allocating an occupied plot`.
- **Small commits:** each commit contains one logical change.
- **Issues:** user stories and defects are tracked as GitHub Issues and referenced in commits (e.g. `fixes #12`).
- **Releases:** the submitted version is tagged `v1.0`.
- **Safety:** `.gitignore` excludes IDE settings, caches and virtual environments. No personal data or secrets are committed.

---

## 5. Testing Strategy

| Level | What is tested | Tool | Example |
|---|---|---|---|
| **Class (unit)** | Individual models and rules in isolation | `unittest` | `Plot.allocate()` raises an error when the plot is occupied |
| **Component** | A service with its repository | `unittest` | `AllocationService` blocks a third plot for a standard member |
| **Application** | End-to-end scenarios through the facade | `unittest` | Create site → add plot → register holder → allocate → charge → pay → receipt |
| Manual UI | Tkinter screens | Test case table + screenshots | Invalid email shows an error dialog |

Every defect found is logged (ID, description, cause, fix, commit). This gives the evidence of "testing and correction of defects" the brief asks for.

---

## 6. Definition of Done

A user story is **done** when:
1. The code is implemented in the correct layer and follows PEP 8, with docstrings.
2. Unit tests are written and **all tests pass**.
3. Invalid input is handled with clear error messages.
4. The work is committed with a meaningful message and merged into `main`.
5. The progress log is updated.

---

## 7. Progress Monitoring

- `docs/planning/progress_log.md`: a daily log with sprint reviews and retrospectives.
- GitHub commit history, branches and merges provide objective evidence of progress.
- User stories are completed per sprint and compared with the plan in each sprint review.

## 8. Tools

| Purpose | Tool |
|---|---|
| IDE | PyCharm |
| Language | Python 3.12+ |
| Diagrams | draw.io |
| Report | Microsoft Word, exported to PDF |
| Version control | Git and GitHub (Issues, Projects) |
| Testing | `unittest` (with `pytest` as an optional runner) |
