"""Presentation layer: the Tkinter user interface (Sprint 4).

* ``main_window`` - ``MainWindow``: header, one tab per screen, status bar.
* ``base_view``   - ``BaseView``: abstract base of every screen (Template Method + Observer).
* ``widgets``     - shared ``DataTable``, ``FormDialog``, ``TextDialog`` and helpers.
* one module per screen: sites, plot holders, allocations, payments, reports, announcements.

The views call only the ``GreenRootsFacade``; they contain no business rules.
"""
