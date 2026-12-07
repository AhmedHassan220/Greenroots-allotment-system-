"""The main application window: a header, one tab per screen and a status bar."""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from greenroots.common.errors import GreenRootsError
from greenroots.common.money import format_pence
from greenroots.presentation.allocations_view import AllocationsView
from greenroots.presentation.announcements_view import AnnouncementsView
from greenroots.presentation.base_view import APP_NAME
from greenroots.presentation.payments_view import PaymentsView
from greenroots.presentation.plot_holders_view import PlotHoldersView
from greenroots.presentation.reports_view import ReportsView
from greenroots.presentation.sites_view import SitesView
from greenroots.presentation.theme import apply_theme

APP_TITLE = "GreenRoots Allotment Management System"
EXPORT_FOLDER = "exports"   # excluded from Git in .gitignore, because exports contain personal data
CSV_REPORT_LABELS = {"occupancy": "Occupancy", "outstanding_balances": "Outstanding balances",
                     "payment_history": "Payment history", "charges": "Charges"}
PRIVACY_WARNING = ("The export contains personal data (plot holders' names).\n\n"
                   "Save it only where it will be kept safe, do not share it, and delete it when it is no longer "
                   "needed (UK GDPR). Continue?")

ABOUT_TEXT = (f"{APP_TITLE}\n\nManages allotment sites, plots, plot holders, allocations, maintenance "
              "charges, payments and announcements for GreenRoots Community Association.\n\n"
              "All data is held in memory only and is lost when the program closes. "
              "Use File > Export report (CSV) to save a copy of a report.\n"
              "The demonstration data is fictitious.\n\nCPS7002 Software Design and Development - Assessment 2")

RULES_TEXT = ("Main business rules\n\n"
              "- A plot can only be allocated if it is available (not occupied or unavailable).\n"
              "- Standard members may hold up to 2 plots; concessionary members 1.\n"
              "- An allocation can start at most 30 days in the future; it cannot end in the future.\n"
              "- Annual charge = plot rent (40p per m²) - concession discount (50% of rent) + £15 facilities levy.\n"
              "- A charge is paid in full or in 2 to 4 instalments; each payment must equal the amount due.\n"
              "- A site with occupied plots, an occupied plot, or a plot holder who has a plot or owes money "
              "cannot be removed.")


class MainWindow:
    """Creates the root window and one view per screen, and shows overview figures in a status bar.

    The window owns its views (composition). It does not know how any figure is
    calculated: everything comes from the facade.
    """

    VIEW_CLASSES = (SitesView, PlotHoldersView, AllocationsView, PaymentsView, ReportsView, AnnouncementsView)

    def __init__(self, facade, root: tk.Tk | None = None) -> None:
        self.facade = facade
        self.root = root if root is not None else tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry("1180x700")  # fits a 1366x768 laptop screen
        self.root.minsize(960, 600)
        self.root.report_callback_exception = self._report_unexpected_error  # NFR-01: no stack traces
        apply_theme(self.root)

        self._build_menu()
        self._build_header()
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(8, 0))
        self.views = {}
        for view_class in self.VIEW_CLASSES:
            view = view_class(self.notebook, facade)
            self.notebook.add(view.frame, text=view.title)
            self.views[view.key] = view
        self.status = ttk.Label(self.root, style="Status.TLabel", anchor="w")
        self.status.pack(fill="x", side="bottom", pady=(8, 0))
        self.facade.subscribe(self.refresh_status)  # a plain function can also be an observer
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh_status()

    def _build_menu(self) -> None:
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        csv_menu = tk.Menu(file_menu, tearoff=False)
        for report, label in CSV_REPORT_LABELS.items():
            csv_menu.add_command(label=f"{label}…", command=lambda r=report: self.export_csv(r))
        file_menu.add_cascade(label="Export report (CSV)", menu=csv_menu)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.close)
        menu.add_cascade(label="File", menu=file_menu)
        go_menu = tk.Menu(menu, tearoff=False)
        for view_class in self.VIEW_CLASSES:
            go_menu.add_command(label=view_class.title, command=lambda key=view_class.key: self.show_view(key))
        menu.add_cascade(label="Go to", menu=go_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Business rules", command=lambda: messagebox.showinfo(
            "Business rules", RULES_TEXT, parent=self.root))
        help_menu.add_command(label="About", command=lambda: messagebox.showinfo(
            "About", ABOUT_TEXT, parent=self.root))
        menu.add_cascade(label="Help", menu=help_menu)
        self.root.configure(menu=menu)

    def _build_header(self) -> None:
        """A black banner with the title centred, and a thin green stripe under it."""
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(16, 12))
        header.pack(fill="x")
        self.title_label = ttk.Label(header, text="GreenRoots Allotment Management", style="Header.TLabel",
                                     anchor="center", justify="center")
        self.title_label.pack(fill="x")
        ttk.Label(header, text="GreenRoots Community Association  ·  site, plot, membership and payment records",
                  style="SubHeader.TLabel", anchor="center", justify="center").pack(fill="x")
        ttk.Frame(self.root, style="HeaderStripe.TFrame", height=4).pack(fill="x")

    def refresh_status(self, _event: str | None = None) -> None:
        o = self.facade.system_overview()
        self.status.configure(text=(
            f"{o['sites']} sites   ·   {o['plots']} plots ({o['occupied']} occupied, {o['available']} available, "
            f"{o['unavailable']} unavailable)   ·   occupancy {o['occupancy_rate']}%   ·   "
            f"{o['plot_holders']} plot holders   ·   outstanding {format_pence(o['outstanding_pence'])}"))

    # ------------------------------------------------------------- export (FR-I3)
    def _ask_export_path(self, title: str, default_name: str, extension: str, kind: str) -> str:
        """Warn about personal data, then ask where to save. Returns '' if the user cancels."""
        if not messagebox.askokcancel("Personal data", PRIVACY_WARNING, parent=self.root):
            return ""
        folder = os.path.abspath(EXPORT_FOLDER)
        os.makedirs(folder, exist_ok=True)
        return filedialog.asksaveasfilename(parent=self.root, title=title, initialdir=folder,
                                            initialfile=default_name, defaultextension=extension,
                                            filetypes=[(kind, "*" + extension), ("All files", "*.*")])

    def export_csv(self, report: str) -> str:
        """Export one report to a CSV file chosen by the user. Returns the path ('' if cancelled)."""
        path = self._ask_export_path(f"Export {CSV_REPORT_LABELS[report].lower()} report",
                                     f"greenroots_{report}_{self.facade.today().isoformat()}.csv", ".csv", "CSV files")
        if not path:
            return ""
        try:
            saved, count = self.facade.export_report_csv(report, path)
        except GreenRootsError as error:
            messagebox.showerror(APP_NAME, str(error), parent=self.root)
            return ""
        messagebox.showinfo(APP_NAME, f"{count} row(s) exported to:\n{saved}\n\nIt opens in Excel.", parent=self.root)
        return saved

    def show_view(self, key: str) -> None:
        self.notebook.select(self.views[key].frame)

    def current_view(self):
        selected = self.notebook.select()
        return next(view for view in self.views.values() if str(view.frame) == selected)

    def _report_unexpected_error(self, exc_type, exc_value, _traceback) -> None:
        """Last line of defence: show a message instead of a stack trace and keep running (NFR-02)."""
        messagebox.showerror(APP_NAME, f"Something went wrong and the action was not completed.\n\n"
                                       f"{exc_type.__name__}: {exc_value}", parent=self.root)

    def run(self) -> None:
        self.root.mainloop()

    def close(self) -> None:
        self.facade.unsubscribe(self.refresh_status)
        self.root.destroy()
