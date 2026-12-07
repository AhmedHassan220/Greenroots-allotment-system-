# UML Diagrams

Versions: v1.0 (Sprint 1, 24 Nov) is the original design. v1.1 (Sprint 2–3, 25 Nov) updates both class diagrams to match the implemented code, including the new `common` package (see design document §11). v1.2 (Sprint 4, 26 Nov) updates the presentation layer of the architecture diagram to match the Tkinter code (`BaseView` wraps a `ttk.Frame`, see design document §12). v1.3 (Sprint 5, 27 Nov) adds `DataExporter` as implemented, `DataExportError`, `ReportService.snapshot()` and the facade's export methods (§13). v1.4 (Sprint 6, 1 Dec) shows the simplified design: one `PaymentPlan` class, no `ReceiptBuilder` or `ChargeRates`, a simpler `PlotHolderFactory` and CSV-only export (design document §15). The domain class diagram is v1.2 for the same change.

Every diagram has an editable **draw.io source** (`.drawio`, which you can open at [app.diagrams.net](https://app.diagrams.net) or in draw.io Desktop) and a **PNG export** for the report.

| Diagram | Purpose | Source | Image |
|---|---|---|---|
| Use case diagram | Actors (Administrator, Site Manager) and system functions, with «include»/«extend» relationships | [`use_case_diagram.drawio`](use_case_diagram.drawio) | [PNG](use_case_diagram.png) |
| Domain class diagram | Domain model: classes, attributes, methods, inheritance, composition, associations, multiplicities, enumerations | [`class_diagram_domain.drawio`](class_diagram_domain.drawio) | [PNG](class_diagram_domain.png) |
| Architecture class diagram | Layered architecture (presentation, business logic, data access), services and design patterns | [`class_diagram_architecture.drawio`](class_diagram_architecture.drawio) | [PNG](class_diagram_architecture.png) |
| Sequence diagram – Allocate Plot | Object interactions for the main business rule (US-05/US-06), including the error branch | [`sequence_allocate_plot.drawio`](sequence_allocate_plot.drawio) | [PNG](sequence_allocate_plot.png) |

The design is explained and justified in [`../design/design_document.md`](../design/design_document.md).

## Use Case Diagram
![Use case diagram](use_case_diagram.png)

## Domain Class Diagram
![Domain class diagram](class_diagram_domain.png)

## Architecture Class Diagram
![Architecture class diagram](class_diagram_architecture.png)

## Sequence Diagram – Allocate Plot
![Sequence diagram](sequence_allocate_plot.png)
