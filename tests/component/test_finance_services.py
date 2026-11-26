"""Component tests: ChargeService and PaymentService (requirements (e) and (f))."""

import random
import unittest
from datetime import date, timedelta

from greenroots.business.allocation_service import AllocationService
from greenroots.business.charge_service import ChargeService
from greenroots.business.charging import ChargeCalculator, ChargeRates
from greenroots.business.payment_service import PaymentProcessor, PaymentService
from greenroots.business.plot_holder_service import PlotHolderService
from greenroots.business.site_service import SiteService
from greenroots.common.errors import BusinessRuleError, NotFoundError, PaymentError, ValidationError
from greenroots.data_access import IdGenerator, InMemoryRepository
from greenroots.models import ChargeStatus, PaymentMethod
from tests.helpers import FIXED_TODAY, fixed_today, holder_details


class FinanceTestCase(unittest.TestCase):
    """Builds the services needed to create real allocations and charges."""

    processor = None

    def setUp(self):
        ids = IdGenerator()
        holders_repo = InMemoryRepository("Plot holder")
        self.sites = SiteService(InMemoryRepository("Site"), InMemoryRepository("Site manager"), ids)
        self.holders = PlotHolderService(holders_repo, ids)
        self.allocations = AllocationService(InMemoryRepository("Allocation"), holders_repo, self.sites, ids,
                                             fixed_today)
        self.charges = ChargeService(InMemoryRepository("Charge"), ChargeCalculator(ChargeRates()), ids)
        self.payments = PaymentService(self.charges, InMemoryRepository("Receipt"), ids, self.processor, fixed_today)
        site = self.sites.add_site("Riverside", "Riverside Lane")
        self.big = self.sites.add_plot(site.site_id, 250, "Row A")
        self.small = self.sites.add_plot(site.site_id, 125, "Row B")
        self.standard = self.holders.register("standard", **holder_details(1))
        self.concession = self.holders.register("concessionary", **holder_details(2), concession_reason="Senior")
        start = FIXED_TODAY - timedelta(days=60)
        self.std_alloc = self.allocations.allocate(self.standard.person_id, self.big.plot_id, start)
        self.con_alloc = self.allocations.allocate(self.concession.person_id, self.small.plot_id, start)


class TestChargeService(FinanceTestCase):
    def test_charges_use_the_documented_rules(self):
        """CT-26 FR-E1/E2: 250 m² standard = £115.00; 125 m² concessionary = £40.00."""
        std = self.charges.create_charge(self.std_alloc)
        con = self.charges.create_charge(self.con_alloc)
        self.assertEqual((std.total_pence(), con.total_pence()), (11500, 4000))
        self.assertEqual(std.charge_year, 2026)
        self.assertEqual(con.breakdown.concession_discount_pence, 2500)

    def test_one_charge_per_allocation_per_year(self):
        """CT-27 A second charge for the same year is rejected; another year is allowed."""
        self.charges.create_charge(self.std_alloc)
        with self.assertRaises(BusinessRuleError):
            self.charges.create_charge(self.std_alloc)
        self.charges.create_charge(self.std_alloc, 2027)
        self.assertEqual(len(self.charges.charges_for_allocation(self.std_alloc.allocation_id)), 2)

    def test_outstanding_totals(self):
        """CT-28 FR-E4: outstanding balances per holder and overall."""
        self.charges.create_charge(self.std_alloc)
        self.charges.create_charge(self.con_alloc)
        self.assertEqual(self.charges.outstanding_for_holder(self.standard.person_id), 11500)
        self.assertEqual(self.charges.outstanding_total(), 15500)
        self.assertEqual(len(self.charges.list_charges(unpaid_only=True)), 2)


class TestPaymentService(FinanceTestCase):
    def setUp(self):
        super().setUp()
        self.charge = self.charges.create_charge(self.std_alloc)

    def test_one_off_payment_pays_in_full_and_issues_receipt(self):
        """CT-29 FR-F1/F4/F5: paying the full amount updates the balance and returns a receipt."""
        receipt = self.payments.record_payment(self.charge.charge_id, "Bank Transfer")
        self.assertIs(self.charge.status(), ChargeStatus.PAID)
        self.assertEqual(receipt.payment.amount_pence, 11500)
        self.assertEqual(receipt.payment.transaction_ref, "TXN-000001")
        self.assertIs(receipt.payment.method, PaymentMethod.BANK_TRANSFER)
        self.assertIn("Outstanding:  £0.00", receipt.render())
        self.assertIs(self.payments.get_receipt(receipt.receipt_number), receipt)
        self.assertIs(self.payments.receipt_for_transaction("TXN-000001"), receipt)

    def test_wrong_amount_is_rejected_without_side_effects(self):
        """CT-30 BR-09: an amount that is not the amount due is rejected and nothing is recorded."""
        with self.assertRaises(PaymentError):
            self.payments.record_payment(self.charge.charge_id, "Cash", amount_pence=5000)
        with self.assertRaises(PaymentError):
            self.payments.record_payment(self.charge.charge_id, "Cash", amount_pence=0)
        self.assertEqual(self.charge.payments, [])
        self.assertEqual(self.payments.history(), [])

    def test_instalment_plan_from_unpaid_to_paid(self):
        """CT-31 FR-F2/BR-10: three instalments of £38.33, £38.33, £38.34 pay the charge."""
        self.payments.set_plan(self.charge.charge_id, 3)
        amounts = []
        for _ in range(3):
            receipt = self.payments.record_payment(self.charge.charge_id, "Card")
            amounts.append(receipt.payment.amount_pence)
        self.assertEqual(amounts, [3833, 3833, 3834])
        self.assertEqual([p.instalment_number for p in self.charge.payments], [1, 2, 3])
        self.assertIs(self.charge.status(), ChargeStatus.PAID)
        with self.assertRaises(PaymentError):
            self.payments.record_payment(self.charge.charge_id, "Card")

    def test_plan_cannot_change_after_first_payment(self):
        """CT-32 The payment arrangement is fixed once paying has started."""
        self.payments.set_plan(self.charge.charge_id, 2)
        self.payments.record_payment(self.charge.charge_id, "Cash")
        with self.assertRaises(BusinessRuleError):
            self.payments.set_plan(self.charge.charge_id, 1)
        with self.assertRaises(ValidationError):
            self.payments.set_plan(self.charge.charge_id, 6)

    def test_payment_dates_are_validated(self):
        """CT-33 Payments cannot be dated in the future or before the allocation started."""
        with self.assertRaises(ValidationError):
            self.payments.record_payment(self.charge.charge_id, "Cash", payment_date=FIXED_TODAY + timedelta(days=1))
        with self.assertRaises(ValidationError):
            self.payments.record_payment(self.charge.charge_id, "Cash", payment_date=date(2026, 1, 1))
        with self.assertRaises(ValidationError):
            self.payments.record_payment(self.charge.charge_id, "Bitcoin")

    def test_history_is_sorted_and_filtered(self):
        """CT-34 FR-G4: payment history is oldest first and can be filtered by holder."""
        con_charge = self.charges.create_charge(self.con_alloc)
        self.payments.record_payment(con_charge.charge_id, "Cash", payment_date=FIXED_TODAY - timedelta(days=1))
        self.payments.record_payment(self.charge.charge_id, "Cash", payment_date=FIXED_TODAY - timedelta(days=5))
        history = self.payments.history()
        self.assertEqual([p.charge_id for p in history], [self.charge.charge_id, con_charge.charge_id])
        self.assertEqual(len(self.payments.history(self.concession.person_id)), 1)

    def test_unknown_receipt(self):
        """CT-35 Looking up a missing receipt raises NotFoundError."""
        with self.assertRaises(NotFoundError):
            self.payments.receipt_for_transaction("TXN-999999")


class TestDeclinedPayments(FinanceTestCase):
    processor = PaymentProcessor(decline_rate=1.0, rng=random.Random(7))

    def test_declined_card_payment_records_nothing(self):
        """CT-36 FR-F3: a (simulated) declined card payment raises PaymentError and changes nothing."""
        charge = self.charges.create_charge(self.std_alloc)
        with self.assertRaises(PaymentError):
            self.payments.record_payment(charge.charge_id, "Card")
        self.assertIs(charge.status(), ChargeStatus.UNPAID)
        receipt = self.payments.record_payment(charge.charge_id, "Cash")   # cash is always accepted
        self.assertEqual(receipt.payment.transaction_ref, "TXN-000001")    # no reference wasted on the decline


if __name__ == "__main__":
    unittest.main()
