"""GUI tests: the Tkinter screens driven from code, with the demonstration data loaded.

Message boxes are replaced by mocks and forms are not made modal, so the tests run
without anyone clicking. The windows are hidden (withdrawn). If the computer has no
display (for example a build server) the GUI tests are skipped, not failed.
"""

import unittest
from unittest import mock

try:
    import tkinter as tk
except ImportError:  # a Python installed without Tk cannot run the GUI at all
    raise unittest.SkipTest("tkinter is not installed") from None

from greenroots.demo_data import load_demo_data  # noqa: E402
from greenroots.presentation.main_window import MainWindow  # noqa: E402
from greenroots.presentation.widgets import FormDialog, TextDialog, id_from_choice  # noqa: E402
from tests.helpers import FIXED_TODAY, make_app  # noqa: E402


class TestChoiceHelper(unittest.TestCase):
    """Needs no display, so it always runs."""

    def test_id_is_read_from_the_start_of_a_choice(self):
        """GT-01 Combobox entries give their ID; bracketed options such as '(all sites)' give none (DEF-04)."""
        self.assertEqual(id_from_choice("H-0001  Amira Khan (Standard)"), "H-0001")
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

    def test_screens_show_the_demo_data(self):
        """GT-03 Every main table is filled from the facade."""
        self.assertEqual(len(self.view("sites").sites_table.row_ids()), 3)
        self.assertEqual(len(self.view("holders").table.row_ids()), 6)
        self.assertEqual(len(self.view("allocations").table.row_ids()), 7)
        self.assertEqual(len(self.view("payments").charges_table.row_ids()), 7)
        self.assertEqual(len(self.view("announcements").table.row_ids()), 4)
        self.assertIn("3 sites", self.window.status.cget("text"))

    def test_views_refresh_when_the_facade_reports_a_change(self):
        """GT-04 Observer: a change made through the facade appears on screen without any refresh call."""
        self.app.add_site("Hilltop Gardens", "Hill Road")
        self.assertEqual(len(self.view("sites").sites_table.row_ids()), 4)
        self.assertIn("4 sites", self.window.status.cget("text"))
        self.assertEqual(self.view("reports").kpi_labels["sites"].cget("text"), "4")

    def test_closing_the_window_unsubscribes_every_observer(self):
        """GT-05 Destroyed views stop observing the facade (no leaks, no calls to dead widgets)."""
        self.window.close()
        self.assertEqual(self.app.observer_count, 0)

    def test_unexpected_errors_show_a_message_instead_of_a_stack_trace(self):
        """GT-06 NFR-01/NFR-02: an unexpected error in a callback is reported in a message box."""
        self.window._report_unexpected_error(ValueError, ValueError("boom"), None)
        self.assertIn("ValueError: boom", self.last_error())


class TestForms(GuiTestCase):
    def test_add_site_through_the_form(self):
        """GT-07 Filling in and submitting the Add site form creates the site and closes the form."""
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
        """GT-08 A validation error is shown and the form stays open so the user can correct it."""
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

    def test_allocate_plot_shows_the_new_charge(self):
        """GT-09 Allocating through the form creates the allocation and reports its charge breakdown."""
        dialog = self.view("allocations").allocate()
        dialog.set_value("holder", "H-0006  George Evans (Standard)")
        dialog.set_value("plot", "P-0005  Riverside Allotments, Row C, Plot 1 (250 m²)")
        dialog.submit()
        self.assertTrue(dialog.succeeded)
        self.assertEqual(len(self.view("allocations").table.row_ids()), 8)
        message = self.showinfo.call_args[0][1]
        self.assertIn("Total: £115.00", message)

    def test_business_rule_errors_are_shown_not_raised(self):
        """GT-10 BR-04 refused in the GUI: a holder at the plot limit gets a message, nothing changes."""
        dialog = self.view("allocations").allocate()
        dialog.set_value("holder", "H-0001  Amira Khan (Standard)")
        dialog.set_value("plot", "P-0005  Riverside Allotments, Row C, Plot 1 (250 m²)")
        dialog.submit()
        self.assertFalse(dialog.succeeded)
        self.assertIn("the limit is 2", self.last_error())
        self.assertEqual(len(self.app.list_allocations()), 7)
        dialog.destroy()

    def test_removing_a_holder_with_a_plot_is_refused_with_a_message(self):
        """GT-11 BR-08 through run_action: the error is shown and the holder is kept."""
        holders = self.view("holders")
        holders.table.select("H-0001")
        self.assertIsNone(holders.remove_holder())
        self.assertIn("still holds a plot", self.last_error())
        self.assertEqual(len(self.app.list_plot_holders()), 6)

    def test_record_payment_shows_a_receipt(self):
        """GT-12 The payment form is pre-filled with the amount due; paying shows the receipt."""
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
    def test_plot_holder_search_and_membership_filter(self):
        """GT-13 Search by text and filter by membership type."""
        holders = self.view("holders")
        holders.search_text.set("khan")
        holders.refresh()
        self.assertEqual(holders.table.row_ids(), ["H-0001"])
        holders.clear_filters()
        holders.membership_filter.set("Concessionary")
        holders.refresh()
        self.assertEqual(holders.table.row_ids(), ["H-0003", "H-0005"])

    def test_report_site_filter(self):
        """GT-14 Occupancy report for all sites and for one site (regression test for DEF-04)."""
        reports = self.view("reports")
        self.assertEqual(reports.occupancy_site.get(), "(all sites)")
        self.assertEqual(len(reports.occupancy_table.row_ids()), 12)
        reports.occupancy_site.set("S-0002  Oakfield Community Gardens")
        reports.refresh()
        self.assertEqual(len(reports.occupancy_table.row_ids()), 4)

    def test_selecting_a_site_shows_its_plots(self):
        """GT-15 The plots tab follows the selected site."""
        sites = self.view("sites")
        sites.sites_table.select("S-0002")
        sites.refresh_details()
        self.assertEqual(sites.plots_table.row_ids(), ["P-0007", "P-0008", "P-0009", "P-0010"])
        sites.status_filter.set("Available")
        sites.refresh_details()
        self.assertEqual(sites.plots_table.row_ids(), ["P-0009", "P-0010"])


if __name__ == "__main__":
    unittest.main()
