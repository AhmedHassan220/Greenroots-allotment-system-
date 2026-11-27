"""GreenRoots Allotment Management System - application entry point.

Run ``python main.py`` to open the Tkinter interface. It starts with fictitious
demonstration data so every screen has something to show; all data is held in
memory only. ``python console_demo.py`` runs the console demonstration instead.

Only modules permitted by the assessment brief are imported anywhere in the project.
"""

from greenroots.app_factory import build_application
from greenroots.demo_data import load_demo_data
from greenroots.presentation.main_window import MainWindow


def main() -> None:
    """Build the application (composition root), load the demo data and open the main window."""
    app = build_application()
    load_demo_data(app)
    MainWindow(app).run()


if __name__ == "__main__":
    main()
