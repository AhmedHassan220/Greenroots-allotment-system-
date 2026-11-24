# Risk Register – GreenRoots Allotment Management System

Scoring: **Likelihood (L)** and **Impact (I)** are rated 1 (low) to 5 (high). **Score = L × I**.
🔴 15–25 high · 🟠 8–14 medium · 🟢 1–7 low

Last reviewed: 23 November 2026 (Sprint 0)

| ID | Risk | Category | L | I | Score | Mitigation (prevent) | Contingency (if it happens) | Status |
|---|---|---|---|---|---|---|---|---|
| R1 | Scope creep or over-engineering, e.g. forcing too many design patterns | Scope | 3 | 4 | 🟠 12 | Follow MoSCoW priorities. Apply KISS/YAGNI. Only use patterns with a clear problem to solve. | Remove optional features ("Could" items) first | Open |
| R2 | Falling behind schedule | Schedule | 3 | 5 | 🔴 15 | Short sprints with a daily progress log. A 4-day buffer before the deadline. | Use the buffer. Drop "Could" items. | Open |
| R3 | Using a Python module that the brief does not allow (e.g. `abc`, `datetime`) | Compliance | 3 | 4 | 🟠 12 | Confirm with the module tutor. Keep the use of these modules isolated. | Replace with `NotImplementedError` base classes and a custom date class | Open – awaiting tutor |
| R4 | In-memory data is lost when the application closes | Technical | 5 | 2 | 🟠 10 | This is by design (brief requirement). Provide demo seed data on start-up. | Optional user-initiated JSON export | Accepted |
| R5 | Loss of source code (laptop failure, accidental deletion) | Technical | 2 | 5 | 🟠 10 | Push to GitHub at the end of every working session | Clone again from GitHub | Open |
| R6 | Tkinter interface takes longer than planned | Technical | 3 | 3 | 🟠 9 | Keep all logic in the business layer so the UI stays thin | Fall back to a menu-driven interface (also allowed by the brief) | Open |
| R7 | Rounding errors in charges, instalments or balances | Quality | 3 | 4 | 🟠 12 | Store money as integer pence. The last instalment absorbs the remainder. Unit tests cover edge cases. | Fix and add a regression test. Log the defect. | Open |
| R8 | Report exceeds the 3,000-word limit, so the extra text is ignored | Assessment | 3 | 4 | 🟠 12 | Draft the report against a word budget per section. Diagrams, tables and test logs go in appendices. | Cut descriptive text and keep the evaluation | Open |
| R9 | Unclear academic-integrity or AI-use policy | Compliance | 3 | 5 | 🔴 15 | Ask the module tutor. Follow the university academic integrity policy. Declare any tool use as required. | Adjust the declaration in the report | Open – awaiting tutor |
| R10 | Mishandling of personal data about plot holders | Ethical / Legal | 2 | 4 | 🟠 8 | Data minimisation, no automatic persistence, fictitious test data only, no real personal data in Git | Remove the data and rewrite the Git history if needed | Open |
| R11 | Git mistakes (merge conflicts, committing unwanted files) | Technical | 2 | 3 | 🟢 6 | Small, frequent commits. Short-lived branches. A `.gitignore` from day one. | Resolve the conflict and document it as problem-solving evidence | Open |
| R12 | Illness or other unavailability | People | 2 | 4 | 🟠 8 | Work ahead of plan. Keep the buffer days free. | Use the university Extenuating Circumstances process | Open |

## Review History

| Date | Sprint | Change |
|---|---|---|
| 23 Nov 2026 | 0 | Initial risk identification (R1–R12) |
