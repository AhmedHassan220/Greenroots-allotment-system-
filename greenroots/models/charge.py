"""Annual maintenance charges (FR-E1 to FR-E4)."""

from greenroots.common.errors import BusinessRuleError, PaymentError, ValidationError
from greenroots.common.money import format_pence
from greenroots.common.validators import require_int_in_range, require_text
from greenroots.models.allocation import Allocation
from greenroots.models.enums import ChargeStatus
from greenroots.models.payment import OneOffPlan, Payment, PaymentPlan


class ChargeBreakdown:
    """Value object holding the parts of a charge in pence. It never changes after creation."""

    def __init__(self, plot_rent_pence: int, facilities_levy_pence: int, concession_discount_pence: int = 0) -> None:
        for name, value in (("Plot rent", plot_rent_pence), ("Facilities levy", facilities_levy_pence),
                            ("Concession discount", concession_discount_pence)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValidationError(f"{name} must be a whole number of pence, zero or more.")
        if concession_discount_pence > plot_rent_pence:
            raise ValidationError("Concession discount cannot be larger than the plot rent.")
        self._plot_rent_pence = plot_rent_pence
        self._facilities_levy_pence = facilities_levy_pence
        self._concession_discount_pence = concession_discount_pence

    @property
    def plot_rent_pence(self) -> int:
        return self._plot_rent_pence

    @property
    def facilities_levy_pence(self) -> int:
        return self._facilities_levy_pence

    @property
    def concession_discount_pence(self) -> int:
        return self._concession_discount_pence

    @property
    def total_pence(self) -> int:
        return self._plot_rent_pence - self._concession_discount_pence + self._facilities_levy_pence

    def lines(self) -> list[tuple[str, int]]:
        """Return the breakdown as (label, pence) rows for display (FR-E3)."""
        rows = [("Plot rent", self._plot_rent_pence)]
        if self._concession_discount_pence:
            rows.append(("Concession discount", -self._concession_discount_pence))
        rows.append(("Shared facilities levy", self._facilities_levy_pence))
        rows.append(("Total", self.total_pence))
        return rows


class MaintenanceCharge:
    """The annual charge for one allocation. It is the Information Expert for its
    own balance: totals and status are always calculated from the payments made,
    so they can never get out of step."""

    def __init__(self, charge_id: str, allocation: Allocation, charge_year: int,
                 breakdown: ChargeBreakdown, payment_plan: PaymentPlan | None = None) -> None:
        if not isinstance(allocation, Allocation):
            raise ValidationError("A charge needs an allocation.")
        if not isinstance(breakdown, ChargeBreakdown):
            raise ValidationError("A charge needs a breakdown.")
        self._charge_id = require_text(charge_id, "Charge ID", 20)
        self._allocation = allocation
        self._charge_year = require_int_in_range(charge_year, "Charge year", 2000, 2100)
        self._breakdown = breakdown
        self._payment_plan: PaymentPlan = payment_plan if payment_plan is not None else OneOffPlan()
        self._payments: list[Payment] = []

    @property
    def charge_id(self) -> str:
        return self._charge_id

    @property
    def allocation(self) -> Allocation:
        return self._allocation

    @property
    def charge_year(self) -> int:
        return self._charge_year

    @property
    def breakdown(self) -> ChargeBreakdown:
        return self._breakdown

    @property
    def payment_plan(self) -> PaymentPlan:
        return self._payment_plan

    @property
    def payments(self) -> list[Payment]:
        return list(self._payments)

    def total_pence(self) -> int:
        return self._breakdown.total_pence

    def paid_pence(self) -> int:
        return sum(payment.amount_pence for payment in self._payments)

    def outstanding_pence(self) -> int:
        return self.total_pence() - self.paid_pence()

    def is_paid(self) -> bool:
        return self.outstanding_pence() <= 0

    def status(self) -> ChargeStatus:
        if self.is_paid():
            return ChargeStatus.PAID
        return ChargeStatus.PART_PAID if self._payments else ChargeStatus.UNPAID

    def set_payment_plan(self, plan: PaymentPlan) -> None:
        """Choose the payment arrangement. It is fixed once the first payment is made."""
        if not isinstance(plan, PaymentPlan):
            raise ValidationError("Unknown payment arrangement.")
        if self._payments:
            raise BusinessRuleError(f"Charge {self._charge_id} already has payments; "
                                    "its payment plan can no longer change.")
        self._payment_plan = plan

    def instalment_schedule(self) -> list[int]:
        return self._payment_plan.instalment_amounts(self.total_pence())

    def next_instalment_number(self) -> int:
        return len(self._payments) + 1

    def next_due_pence(self) -> int:
        """The amount the next payment must be, according to the payment plan."""
        if self.is_paid():
            return 0
        schedule = self.instalment_schedule()
        index = len(self._payments)
        return schedule[index] if index < len(schedule) else self.outstanding_pence()

    def check_payment_amount(self, amount_pence: int) -> None:
        """Raise PaymentError unless ``amount_pence`` is exactly the next amount due (BR-09, BR-10)."""
        if self.is_paid():
            raise PaymentError(f"Charge {self._charge_id} is already fully paid.")
        due = self.next_due_pence()
        if amount_pence != due:
            raise PaymentError(f"The next payment for charge {self._charge_id} ({self._payment_plan.describe()}) "
                               f"must be {format_pence(due)}, not {format_pence(amount_pence)}.")

    def add_payment(self, payment: Payment) -> None:
        if not isinstance(payment, Payment):
            raise ValidationError("Only payments can be added to a charge.")
        if payment.charge_id != self._charge_id:
            raise PaymentError(f"Payment {payment.transaction_ref} belongs to a different charge.")
        self.check_payment_amount(payment.amount_pence)
        self._payments.append(payment)

    def __str__(self) -> str:
        return (f"{self._charge_id} ({self._charge_year}) {format_pence(self.total_pence())}, "
                f"outstanding {format_pence(self.outstanding_pence())} [{self.status().value}]")
