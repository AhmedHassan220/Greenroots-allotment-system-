"""GUI tests: the Tkinter screens driven from code, with the demonstration data loaded.

Message boxes are replaced by mocks and forms are not made modal, so the tests run
without anyone clicking. The windows are hidden (withdrawn). If the computer has no
display (for example a build server) the GUI tests are skipped, not failed.
"""

import unittest
from unittest import mock

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:  # a Python installed without Tk cannot run the GUI at all
    raise unittest.SkipTest("tkinter is not installed") from None

import os  # noqa: E402

from greenroots.demo_data import load_demo_data  # noqa: E402
from greenroots.presentation import theme  # noqa: E402
from greenroots.presentation.main_window import MainWindow  # noqa: E402
from greenroots.presentation.widgets import FormDialog, TextDialog, id_from_choice  # noqa: E402
from tests.helpers import FIXED_TODAY, make_app, output_folder  # noqa: E402


class TestChoiceHelper(unittest.TestCase):
    """Needs no display, so it always runs."""

    def test_id_is_read_from_the_start_of_a_choice(self):
        """GT-01 Combobox entries give their ID; bracketed options such as '(all sites)' give none (DEF-04)."""
        self.assertEqual(id_from_choice("H-0001  Bilal Ahmed (Standard)"), "H-0001")
        self.assertEqual(id_from_choice("(none)"), "")
        self.assertEqual(id_from_choice("(all sites)"), "")
        self.assertEqual(id_from_choice(""), "")
        self.assertEqual(id_from_choice(None), "")


class GuiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            probe = tk.Tk()
        except tk.TclError as error:
            raise unittest.SkipTest(f"No display available for GUI tests: {error}") from None
        probe.destroy()

    def setUp(self):
        self.app = make_app()
        load_demo_data(self.app, FIXED_TODAY)
        patches = [mock.patch("tkinter.messagebox.showerror"), mock.patch("tkinter.messagebox.showinfo"),
                   mock.patch("tkinter.messagebox.askyesno", return_value=True),
                   mock.patch.object(FormDialog, "show", lambda dialog: dialog)]
        self.showerror, self.showinfo, self.askyesno, _ = [patch.start() for patch in patches]
        for patch in patches:
            self.addCleanup(patch.stop)
        root = tk.Tk()
        root.withdraw()
        self.window = MainWindow(self.app, root)
        self.addCleanup(self._close_window)

    def _close_window(self):
        try:
            self.window.close()
        except tk.TclError:
            pass

    def view(self, key):
        return self.window.views[key]

    def last_error(self) -> str:
        return self.showerror.call_args[0][1] if self.showerror.call_args else ""


class TestMainWindow(GuiTestCase):
    def test_window_has_one_tab_per_screen_and_every_view_observes_the_facade(self):
        """GT-02 Six screens are created and each one (plus the status bar) subscribes to the facade."""
        self.assertEqual(list(self.window.views), ["sites", "holders", "allocations", "payments", "reports",
                                                   "announcements"])
        self.assertEqual(len(self.window.notebook.tabs()), 6)
        self.assertEqual(self.app.observer_count, 7)
        self.window.show_view("payments")
        self.assertIs(self.window.current_view(), self.view("payments"))

    def test_views_refresh_when_the_facade_reports_a_change(self):
        """GT-03 Observer: a change made through the facade appears on screen without any refresh call."""
        self.app.add_site("Hilltop Gardens", "Hill Road")
        self.assertEqual(len(self.view("sites").sites_table.row_ids()), 4)
        self.assertIn("4 sites", self.window.status.cget("text"))
        self.assertEqual(self.view("reports").kpi_labels["sites"].cget("text"), "4")

    def test_theme_uses_the_agreed_palette_and_a_centred_header(self):
        """GT-04 Black header with the title centred; light blue buttons, green confirm buttons, zinc headings."""
        style = ttk.Style(self.window.root)
        self.assertEqual(style.lookup("Header.TFrame", "background"), theme.BLACK)
        self.assertEqual(style.lookup("TButton", "background"), theme.LIGHT_BLUE)
        self.assertEqual(style.lookup("TButton", "foreground"), theme.NAVY)
        self.assertEqual(style.lookup("Accent.TButton", "background"), theme.GREEN)
        self.assertEqual(style.lookup("Treeview.Heading", "background"), theme.ZINC_800)
        self.assertEqual(style.lookup("TFrame", "background"), theme.BEIGE)
        self.assertEqual(str(self.window.title_label.cget("anchor")), "center")

    def test_unexpected_errors_show_a_message_instead_of_a_stack_trace(self):
        """GT-05 NFR-01/NFR-02: an unexpected error in a callback is reported in a message box."""
        self.window._report_unexpected_error(ValueError, ValueError("boom"), None)
        self.assertIn("ValueError: boom", self.last_error())


class TestForms(GuiTestCase):
    def test_add_site_through_the_form(self):
        """GT-06 Filling in and submitting the Add site form creates the site and closes the form."""
        dialog = self.view("sites").add_site()
        dialog.set_value("name", "Hilltop Gardens")
        dialog.set_value("location", "Hill Road, Greenfield")
        dialog.set_value("description", "Two lines\nof description")
        dialog.submit()
        self.assertTrue(dialog.succeeded)
        self.assertFalse(dialog.winfo_exists())
        site = next(s for s in self.app.list_sites() if s.name == "Hilltop Gardens")
        self.assertEqual(site.description, "Two lines\nof description")
        self.assertEqual(self.view("sites").sites_table.selected_id(), site.site_id)

    def test_invalid_input_keeps_the_form_open_and_changes_nothing(self):
        """GT-07 A validation error is shown and the form stays open so the user can correct it."""
        sites = self.view("sites")
        sites.sites_table.select("S-0001")
        dialog = sites.add_plot()
        dialog.set_value("size", "abc")
        dialog.set_value("location", "Row D, Plot 1")
        dialog.submit()
        self.assertFalse(dialog.succeeded)
        self.assertTrue(dialog.winfo_exists())
        self.assertIn("must be a number", self.last_error())
        self.assertEqual(len(self.app.list_plots("S-0001")), 6)
        dialog.destroy()

    def test_business_rule_errors_are_shown_not_raised(self):
        """GT-08 BR-04 refused in the GUI: a holder at the plot limit gets a message, nothing changes."""
        dialog = self.view("allocations").allocate()
        dialog.set_value("holder", "H-0001  Bilal Ahmed (Standard)")
        dialog.set_value("plot", "P-0005  Riverside Allotments, Row C, Plot 1 (250 m²)")
        dialog.submit()
        self.assertFalse(dialog.succeeded)
        self.assertIn("the limit is 2", self.last_error())
        self.assertEqual(len(self.app.list_allocations()), 7)
        dialog.destroy()

    def test_record_payment_shows_a_receipt(self):
        """GT-09 The payment form is pre-filled with the amount due; paying shows the receipt."""
        payments = self.view("payments")
        payments.charges_table.select("CH-0003")
        dialog = payments.record_payment()
        self.assertEqual(dialog.values()["amount"], "38.34")
        dialog.submit()
        self.assertTrue(dialog.succeeded)
        receipts = [w for w in payments.frame.winfo_children() if isinstance(w, TextDialog)]
        self.assertEqual(len(receipts), 1)
        self.assertIn("Payment Receipt", receipts[0].content())
        row = payments.charges_table.row_values("CH-0003")
        self.assertEqual(row[7], "Paid")


class TestFilters(GuiTestCase):
    def test_report_site_filter(self):
        """GT-10 Occupancy report for all sites and for one site (regression test for DEF-04)."""
        reports = self.view("reports")
        self.assertEqual(reports.occupancy_site.get(), "(all sites)")
        self.assertEqual(len(reports.occupancy_table.row_ids()), 12)
        reports.occupancy_site.set("S-0002  Oakfield Community Gardens")
        reports.refresh()
        self.assertEqual(len(reports.occupancy_table.row_ids()), 4)


class TestExport(GuiTestCase):
    def test_export_from_the_menu_warns_about_personal_data(self):
        """GT-11 FR-I3/NFR-07: export only after the privacy warning; cancelling writes nothing."""
        folder = output_folder(self, "gui_export")
        target = os.path.join(folder, "balances.csv")
        with mock.patch("tkinter.messagebox.askokcancel", return_value=False), \
                mock.patch("tkinter.filedialog.asksaveasfilename", return_value=target) as ask_path:
            self.assertEqual(self.window.export_csv("outstanding_balances"), "")
            ask_path.assert_not_called()
        self.assertFalse(os.path.exists(target))
        with mock.patch("tkinter.messagebox.askokcancel", return_value=True), \
                mock.patch("tkinter.filedialog.asksaveasfilename", return_value=target):
            saved = self.window.export_csv("outstanding_balances")
        self.assertTrue(os.path.isfile(saved))
        self.assertIn("4 row(s) exported", self.showinfo.call_args[0][1])


if __name__ == "__main__":
    unittest.main()
