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
- **Goal met:** requirements, plan, risks and repository were completed and pushed (3 commits).
- **Went well:** breaking the brief into traceable requirements (FR-A1 to FR-I4) made the scope clear.
- **To improve:** one GitHub web upload stalled while processing and was retried. The stalled upload later completed on its own, which created an empty duplicate commit (`ade5630`, 0 files changed). It is harmless, so main's history was not rewritten. Lesson: wait until every file has finished uploading before committing, and confirm each commit in the history before the next step.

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
- Work done on branch `docs/uml-design` and merged into `main` through a pull request.

**Decisions**
- Rejected Singleton for `ChargeRates`: it would introduce hidden global state and make tests harder. A plain object is injected instead (design document §6.2).
- `AllotmentSite` owns its plots (aggregate root). There is no separate plot repository (DD-03).
- Allocations are ended, not deleted, to keep history for reports (DD-04).

**Blockers / questions**
- Q1 (`abc`/`datetime`) and Q2 (AI-use policy) are still awaiting the tutor's reply. The design records a fallback (DD-07).

**Next (Sprint 2 – 25–26 Nov)**
- Implement `models` and `data_access`, then the site, holder and allocation services, with unit tests.
