"""Class-level tests: charge breakdowns, payment plans and maintenance charges."""

import unittest
from datetime import date

from greenroots.common.errors import PaymentError, ValidationError
from greenroots.models import (Allocation, ChargeBreakdown, ChargeStatus, MaintenanceCharge, Payment,
                               PaymentMethod, PaymentPlan, Plot, StandardMember)

START = date(2026, 5, 1)


def make_allocation():
    holder = StandardMember("H-0001", "Bilal Ahmed", "bilalahmed@gmail.com", "07700900201", "4 Elm Close")
    plot = Plot("P-0001", "S-0001", 250, "Row A, Plot 1")
    plot.mark_occupied()
    return Allocation("AL-0001", holder, plot, START)


def make_charge(total_rent=10000, levy=1500, discount=0, plan=None):
    return MaintenanceCharge("CH-0001", make_allocation(), 2026, ChargeBreakdown(total_rent, levy, discount), plan)


def pay(charge, amount, n=1):
    return Payment(f"TXN-{n:06d}", charge.charge_id, amount, START, PaymentMethod.CARD, charge.next_instalment_number())


class TestChargeBreakdown(unittest.TestCase):
    def test_total_and_lines(self):
        """UT-14 Total = rent - discount + levy; the breakdown lists every part."""
        breakdown = ChargeBreakdown(5000, 1500, 2500)
        self.assertEqual(breakdown.total_pence, 4000)
        self.assertEqual(breakdown.lines(), [("Plot rent", 5000), ("Concession discount", -2500),
                                             ("Shared facilities levy", 1500), ("Total", 4000)])


class TestPaymentPlans(unittest.TestCase):
    def test_instalments_absorb_the_remainder_in_the_last_payment(self):
        """UT-15 BR-10: 11500p in 3 instalments is 3833 + 3833 + 3834."""
        amounts = PaymentPlan(3).instalment_amounts(11500)
        self.assertEqual(amounts, [3833, 3833, 3834])
        self.assertEqual(sum(amounts), 11500)

    def test_payment_count_must_be_1_to_4(self):
        """UT-16 BR-10: a charge is paid in 1 payment (in full) or 2 to 4 instalments; nothing else."""
        self.assertEqual(PaymentPlan(1).describe(), "One-off payment")
        self.assertEqual(PaymentPlan(1).instalment_amounts(11500), [11500])
        for bad in (0, 5, "two"):
            with self.subTest(count=bad), self.assertRaises(ValidationError):
                PaymentPlan(bad)


class TestMaintenanceCharge(unittest.TestCase):
    def test_status_moves_from_unpaid_to_part_paid_to_paid(self):
        """UT-17 Status and balance are recalculated after every payment (FR-E4)."""
        charge = make_charge(plan=PaymentPlan(2))
        self.assertIs(charge.status(), ChargeStatus.UNPAID)
        charge.add_payment(pay(charge, 5750, 1))
        self.assertIs(charge.status(), ChargeStatus.PART_PAID)
        self.assertEqual(charge.outstanding_pence(), 5750)
        charge.add_payment(pay(charge, 5750, 2))
        self.assertIs(charge.status(), ChargeStatus.PAID)
        self.assertEqual(charge.next_due_pence(), 0)

    def test_payment_must_match_the_next_amount_due(self):
        """UT-18 BR-09/BR-10: a wrong amount is rejected and nothing changes."""
        charge = make_charge()
        with self.assertRaises(PaymentError):
            charge.add_payment(pay(charge, 5000))
        self.assertEqual(charge.payments, [])


if __name__ == "__main__":
    unittest.main()
