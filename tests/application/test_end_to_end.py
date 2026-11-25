"""Application-level tests: complete user scenarios through the facade, as the GUI will use it."""

import unittest
from datetime import timedelta

from greenroots.business import facade as events
from greenroots.common.errors import BusinessRuleError, GreenRootsError, NotFoundError
from greenroots.common.money import format_pence
from greenroots.demo_data import load_demo_data
from greenroots.models import ChargeStatus, PlotStatus
from tests.helpers import FIXED_TODAY, holder_details, make_app


class TestEndToEndScenarios(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.events = []
        self.app.subscribe(self.events.append)  # a function observer, like a view's update()

    def test_full_lifecycle_from_site_to_receipt(self):
        """AT-01 Site -> plot -> holder -> allocation -> charge -> instalments -> receipt -> reports."""
        a = self.app
        site = a.add_site("Riverside", "Riverside Lane")
        plot = a.add_plot(site.site_id, 250, "Row A, Plot 1")
        holder = a.register_plot_holder("standard", **holder_details(1))
        allocation, charge = a.allocate_plot(holder.person_id, plot.plot_id, FIXED_TODAY - timedelta(days=10))
        self.assertIs(plot.status, PlotStatus.OCCUPIED)
        self.assertEqual(format_pence(charge.total_pence()), "£115.00")
        a.set_payment_plan(charge.charge_id, 2)
        first = a.record_payment(charge.charge_id, "Card")
        self.assertIs(charge.status(), ChargeStatus.PART_PAID)
        second = a.record_payment(charge.charge_id, "Cash")
        self.assertIs(charge.status(), ChargeStatus.PAID)
        self.assertEqual([first.payment.amount_pence, second.payment.amount_pence], [5750, 5750])
        self.assertIn("Status:       Paid", second.render())
        self.assertEqual(a.system_overview()["outstanding_pence"], 0)
        a.end_allocation(allocation.allocation_id)
        self.assertTrue(plot.is_available())

    def test_observers_are_told_about_changes(self):
        """AT-02 Observer: each change notifies subscribers with the right event."""
        site = self.app.add_site("Riverside", "Riverside Lane")
        plot = self.app.add_plot(site.site_id, 125, "Row A")
        holder = self.app.register_plot_holder("standard", **holder_details(1))
        self.app.allocate_plot(holder.person_id, plot.plot_id)
        self.app.publish_announcement(site.site_id, "Hello", "Welcome")
        self.assertEqual(self.events, [events.SITES_CHANGED, events.SITES_CHANGED, events.HOLDERS_CHANGED,
                                       events.ALLOCATIONS_CHANGED, events.PAYMENTS_CHANGED,
                                       events.ANNOUNCEMENTS_CHANGED])

    def test_failed_operations_do_not_notify_or_change_data(self):
        """AT-03 A rejected request changes nothing and sends no event (NFR-02)."""
        site = self.app.add_site("Riverside", "Riverside Lane")
        plot = self.app.add_plot(site.site_id, 125, "Row A")
        a = self.app.register_plot_holder("standard", **holder_details(1))
        b = self.app.register_plot_holder("standard", **holder_details(2))
        self.app.allocate_plot(a.person_id, plot.plot_id)
        count = len(self.events)
        with self.assertRaises(GreenRootsError):
            self.app.allocate_plot(b.person_id, plot.plot_id)
        self.assertEqual(len(self.events), count)
        self.assertEqual(len(self.app.list_allocations()), 1)
        self.assertEqual(len(self.app.list_charges()), 1)

    def test_holder_with_plot_or_debt_cannot_be_removed(self):
        """AT-04 BR-08: remove a holder only when they hold no plot and owe nothing."""
        site = self.app.add_site("Riverside", "Riverside Lane")
        plot = self.app.add_plot(site.site_id, 125, "Row A")
        holder = self.app.register_plot_holder("concessionary", **holder_details(1), concession_reason="Student")
        allocation, charge = self.app.allocate_plot(holder.person_id, plot.plot_id)
        with self.assertRaisesRegex(BusinessRuleError, "still holds a plot"):
            self.app.remove_plot_holder(holder.person_id)
        self.app.end_allocation(allocation.allocation_id)
        with self.assertRaisesRegex(BusinessRuleError, "still owes £40.00"):
            self.app.remove_plot_holder(holder.person_id)
        self.app.record_payment(charge.charge_id, "Cash")
        self.app.remove_plot_holder(holder.person_id)
        with self.assertRaises(NotFoundError):
            self.app.get_plot_holder(holder.person_id)

    def test_site_removal_rules_and_cascade(self):
        """AT-05 BR-06: a site with occupied plots stays; once freed it is removed with its announcements."""
        site = self.app.add_site("Riverside", "Riverside Lane")
        plot = self.app.add_plot(site.site_id, 125, "Row A")
        holder = self.app.register_plot_holder("standard", **holder_details(1))
        allocation, _ = self.app.allocate_plot(holder.person_id, plot.plot_id)
        self.app.publish_announcement(site.site_id, "Notice", "Text")
        with self.assertRaises(BusinessRuleError):
            self.app.remove_site(site.site_id)
        self.app.end_allocation(allocation.allocation_id)
        self.app.remove_site(site.site_id)
        self.assertEqual(self.app.list_sites(), [])
        self.assertEqual(self.app.list_announcements(), [])

    def test_delete_allocation_only_before_payment(self):
        """AT-06 A mistaken allocation can be deleted with its charge, but not after a payment."""
        site = self.app.add_site("Riverside", "Riverside Lane")
        p1, p2 = (self.app.add_plot(site.site_id, 125, row) for row in ("Row A", "Row B"))
        holder = self.app.register_plot_holder("standard", **holder_details(1))
        mistake, _ = self.app.allocate_plot(holder.person_id, p1.plot_id)
        self.app.delete_allocation(mistake.allocation_id)
        self.assertTrue(p1.is_available())
        self.assertEqual(self.app.list_charges(), [])
        kept, charge = self.app.allocate_plot(holder.person_id, p2.plot_id)
        self.app.record_payment(charge.charge_id, "Cash")
        with self.assertRaises(BusinessRuleError):
            self.app.delete_allocation(kept.allocation_id)

    def test_allocation_is_rolled_back_if_charge_creation_fails(self):
        """AT-07 Atomicity: if the charge cannot be created, the allocation is undone."""
        site = self.app.add_site("Riverside", "Riverside Lane")
        plot = self.app.add_plot(site.site_id, 125, "Row A")
        holder = self.app.register_plot_holder("standard", **holder_details(1))

        def broken_create_charge(allocation, charge_year=None):
            raise BusinessRuleError("simulated failure")

        self.app.charges.create_charge = broken_create_charge
        with self.assertRaises(BusinessRuleError):
            self.app.allocate_plot(holder.person_id, plot.plot_id)
        self.assertTrue(plot.is_available())
        self.assertEqual(self.app.list_allocations(), [])

    def test_demo_data_is_consistent(self):
        """AT-08 Demo data loads and every report agrees with the others."""
        load_demo_data(self.app, FIXED_TODAY)
        overview = self.app.system_overview()
        self.assertEqual((overview["sites"], overview["plots"], overview["plot_holders"]), (3, 12, 6))
        self.assertEqual(overview["occupied"] + overview["available"] + overview["unavailable"], overview["plots"])
        balances = sum(row["outstanding_pence"] for row in self.app.outstanding_balances())
        self.assertEqual(balances, overview["outstanding_pence"])
        per_site = sum(self.app.site_summary(s.site_id)["outstanding_pence"] for s in self.app.list_sites())
        self.assertEqual(per_site, overview["outstanding_pence"])
        self.assertEqual(overview["active_allocations"], overview["occupied"])


if __name__ == "__main__":
    unittest.main()
