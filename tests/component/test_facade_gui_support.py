"""Component tests for the facade methods added for the GUI in Sprint 4."""

import unittest
from datetime import timedelta

from greenroots.common.errors import NotFoundError
from tests.helpers import FIXED_TODAY, holder_details, make_app


class TestFacadeGuiSupport(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        site = self.app.add_site("Riverside", "Riverside Lane")
        self.site_id = site.site_id
        plot = self.app.add_plot(site.site_id, 250, "Row A, Plot 1")
        holder = self.app.register_plot_holder("standard", **holder_details(1))
        _, self.charge = self.app.allocate_plot(holder.person_id, plot.plot_id, FIXED_TODAY - timedelta(days=5))

    def test_today_uses_the_injected_clock(self):
        """CT-48 facade.today() returns the same injected date the services use (GUI default dates)."""
        self.assertEqual(self.app.today(), FIXED_TODAY)

    def test_receipt_can_be_found_again_by_transaction(self):
        """CT-49 A receipt can be shown again later from its payment's transaction reference (FR-F5)."""
        receipt = self.app.record_payment(self.charge.charge_id, "Cash")
        again = self.app.receipt_for_transaction(receipt.payment.transaction_ref)
        self.assertIs(again, receipt)
        with self.assertRaises(NotFoundError):
            self.app.receipt_for_transaction("TXN-999999")

    def test_get_announcement_by_id(self):
        """CT-50 An announcement can be looked up by its ID; an unknown ID raises NotFoundError."""
        notice = self.app.publish_announcement(self.site_id, "Open day", "Visitors welcome.", "Event")
        self.assertIs(self.app.get_announcement(notice.announcement_id), notice)
        with self.assertRaises(NotFoundError):
            self.app.get_announcement("AN-9999")


if __name__ == "__main__":
    unittest.main()
