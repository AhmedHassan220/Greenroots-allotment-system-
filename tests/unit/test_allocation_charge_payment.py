"""Class-level tests: allocations, charge breakdowns, maintenance charges, payment plans and receipts."""

import unittest
from datetime import date

from greenroots.common.errors import BusinessRuleError, PaymentError, ValidationError
from greenroots.models import (Allocation, AllocationStatus, Announcement, AnnouncementCategory, ChargeBreakdown,
                               ChargeStatus, InstalmentPlan, MaintenanceCharge, OneOffPlan, Payment, PaymentMethod,
                               Plot, Receipt, StandardMember)

START = date(2026, 5, 1)


def make_allocation():
    holder = StandardMember("H-0001", "Amira Khan", "amira@example.com", "07700 900201", "4 Elm Close")
    plot = Plot("P-0001", "S-0001", 250, "Row A, Plot 1")
    plot.mark_occupied()
    return Allocation("AL-0001", holder, plot, START)


def make_charge(total_rent=10000, levy=1500, discount=0, plan=None):
    return MaintenanceCharge("CH-0001", make_allocation(), 2026, ChargeBreakdown(total_rent, levy, discount), plan)


def pay(charge, amount, n=1):
    return Payment(f"TXN-{n:06d}", charge.charge_id, amount, START, PaymentMethod.CARD, charge.next_instalment_number())


class TestAllocation(unittest.TestCase):
    def test_new_allocation_is_active(self):
        """UT-36 A new allocation is active with no end date."""
        allocation = make_allocation()
        self.assertTrue(allocation.is_active())
        self.assertIsNone(allocation.end_date)

    def test_end_keeps_history(self):
        """UT-37 Ending sets ENDED and the end date (DD-04)."""
        allocation = make_allocation()
        allocation.end(date(2026, 10, 1))
        self.assertIs(allocation.status, AllocationStatus.ENDED)
        self.assertEqual(allocation.end_date, date(2026, 10, 1))

    def test_cannot_end_before_start_or_twice(self):
        """UT-38 End date before the start, or ending twice, is rejected."""
        allocation = make_allocation()
        with self.assertRaises(ValidationError):
            allocation.end(date(2026, 4, 30))
        allocation.end(START)
        with self.assertRaises(BusinessRuleError):
            allocation.end(START)

    def test_ended_allocation_cannot_be_changed_or_transferred(self):
        """UT-39 An ended allocation is read-only."""
        allocation = make_allocation()
        allocation.end(START)
        with self.assertRaises(BusinessRuleError):
            allocation.change_start_date(date(2026, 6, 1))
        with self.assertRaises(BusinessRuleError):
            allocation.transfer_to(Plot("P-0002", "S-0001", 125, "Row B"))

    def test_rejects_wrong_types(self):
        """UT-40 An allocation needs a real plot holder and plot."""
        allocation = make_allocation()
        with self.assertRaises(ValidationError):
            Allocation("AL-0002", "not a holder", allocation.plot, START)
        with self.assertRaises(ValidationError):
            Allocation("AL-0002", allocation.plot_holder, "not a plot", START)


class TestChargeBreakdown(unittest.TestCase):
    def test_total_and_lines(self):
        """UT-41 Total = rent - discount + levy; the breakdown lists every part."""
        breakdown = ChargeBreakdown(5000, 1500, 2500)
        self.assertEqual(breakdown.total_pence, 4000)
        self.assertEqual(breakdown.lines(), [("Plot rent", 5000), ("Concession discount", -2500),
                                             ("Shared facilities levy", 1500), ("Total", 4000)])

    def test_no_discount_line_for_standard_members(self):
        """UT-42 A zero discount is not shown."""
        self.assertNotIn("Concession discount", [label for label, _ in ChargeBreakdown(10000, 1500).lines()])

    def test_invalid_breakdowns(self):
        """UT-43 Negative amounts, floats and discounts above the rent are rejected."""
        for args in ((-1, 0, 0), (100, 1.5, 0), (100, 0, 101), (True, 0, 0)):
            with self.subTest(args=args), self.assertRaises(ValidationError):
                ChargeBreakdown(*args)


class TestPaymentPlans(unittest.TestCase):
    def test_one_off_is_a_single_amount(self):
        """UT-44 A one-off plan has one instalment for the full total."""
        self.assertEqual(OneOffPlan().instalment_amounts(11500), [11500])

    def test_instalments_absorb_the_remainder_in_the_last_payment(self):
        """UT-45 BR-10: 11500p in 3 instalments is 3833 + 3833 + 3834."""
        amounts = InstalmentPlan(3).instalment_amounts(11500)
        self.assertEqual(amounts, [3833, 3833, 3834])
        self.assertEqual(sum(amounts), 11500)

    def test_instalment_count_must_be_2_to_4(self):
        """UT-46 BR-10: only 2, 3 or 4 instalments are allowed."""
        for bad in (1, 5, 0, "two"):
            with self.subTest(count=bad), self.assertRaises(ValidationError):
                InstalmentPlan(bad)


class TestMaintenanceCharge(unittest.TestCase):
    def test_status_moves_from_unpaid_to_part_paid_to_paid(self):
        """UT-47 Status and balance are recalculated after every payment (FR-E4)."""
        charge = make_charge(plan=InstalmentPlan(2))
        self.assertIs(charge.status(), ChargeStatus.UNPAID)
        charge.add_payment(pay(charge, 5750, 1))
        self.assertIs(charge.status(), ChargeStatus.PART_PAID)
        self.assertEqual(charge.outstanding_pence(), 5750)
        charge.add_payment(pay(charge, 5750, 2))
        self.assertIs(charge.status(), ChargeStatus.PAID)
        self.assertEqual(charge.next_due_pence(), 0)

    def test_payment_must_match_the_next_amount_due(self):
        """UT-48 BR-09/BR-10: a wrong amount is rejected and nothing changes."""
        charge = make_charge()
        with self.assertRaises(PaymentError):
            charge.add_payment(pay(charge, 5000))
        self.assertEqual(charge.payments, [])

    def test_cannot_pay_a_paid_charge(self):
        """UT-49 A fully paid charge accepts no more payments."""
        charge = make_charge()
        charge.add_payment(pay(charge, 11500))
        with self.assertRaises(PaymentError):
            charge.check_payment_amount(1)

    def test_plan_is_fixed_after_first_payment(self):
        """UT-50 The payment plan cannot change once a payment is made."""
        charge = make_charge()
        charge.set_payment_plan(InstalmentPlan(4))
        charge.add_payment(pay(charge, charge.next_due_pence()))
        with self.assertRaises(BusinessRuleError):
            charge.set_payment_plan(OneOffPlan())

    def test_payment_for_another_charge_is_rejected(self):
        """UT-51 A payment must reference this charge."""
        charge = make_charge()
        other = Payment("TXN-000001", "CH-9999", 11500, START, PaymentMethod.CASH, 1)
        with self.assertRaises(PaymentError):
            charge.add_payment(other)

    def test_payments_list_is_a_copy(self):
        """UT-52 The payment list cannot be changed from outside."""
        charge = make_charge()
        charge.payments.append("junk")
        self.assertEqual(charge.payments, [])


class TestPaymentReceiptAnnouncement(unittest.TestCase):
    def test_invalid_payments(self):
        """UT-53 Payments need a positive whole-pence amount and a known method."""
        for amount in (0, -100, 12.5, True):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                Payment("TXN-000001", "CH-0001", amount, START, PaymentMethod.CASH, 1)
        with self.assertRaises(ValidationError):
            Payment("TXN-000001", "CH-0001", 100, START, "Cash", 1)

    def test_receipt_render(self):
        """UT-54 A receipt renders its number, date and lines."""
        payment = Payment("TXN-000001", "CH-0001", 6500, START, PaymentMethod.CASH, 1)
        text = Receipt("RC-0001", payment, START, ["AMOUNT PAID:  £65.00"]).render()
        for expected in ("RC-0001", "2026-05-01", "AMOUNT PAID:  £65.00", "GREENROOTS"):
            self.assertIn(expected, text)

    def test_announcement_update_and_summary(self):
        """UT-55 Announcements validate their fields and can be updated."""
        notice = Announcement("AN-0001", "S-0001", "Hedge cutting", "Next week",
                              AnnouncementCategory.MAINTENANCE, START)
        notice.update(title="Hedge cutting moved", category=AnnouncementCategory.EVENT)
        self.assertEqual(notice.summary(), "[2026-05-01] Event: Hedge cutting moved")
        with self.assertRaises(ValidationError):
            notice.update(title="")
        with self.assertRaises(ValidationError):
            Announcement("AN-0002", "S-0001", "Title", "Text", "Event", START)


if __name__ == "__main__":
    unittest.main()
