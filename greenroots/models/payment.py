"""Payment arrangements, payments and receipts (FR-F1 to FR-F5)."""

from datetime import date

from greenroots.common.errors import ValidationError
from greenroots.common.money import format_pence
from greenroots.common.validators import require_date, require_int_in_range, require_text
from greenroots.models.enums import PaymentMethod


class PaymentPlan:
    """How a charge is paid: in full (1 payment) or in 2 to 4 instalments (BR-10)."""

    MAX_INSTALMENTS = 4

    def __init__(self, instalments: int = 1) -> None:
        self._count = require_int_in_range(instalments, "Number of payments", 1, self.MAX_INSTALMENTS)

    def instalment_count(self) -> int:
        return self._count

    def describe(self) -> str:
        return "One-off payment" if self._count == 1 else f"{self._count} instalments"

    def instalment_amounts(self, total_pence: int) -> list[int]:
        """Split the total into equal payments; the last one takes the remainder,
        e.g. 1000p in 3 -> [333, 333, 334]."""
        if total_pence < 0:
            raise ValidationError("Total amount cannot be negative.")
        base = total_pence // self._count
        amounts = [base] * self._count
        amounts[-1] += total_pence - base * self._count
        return amounts


class Payment:
    """One payment transaction against a maintenance charge."""

    def __init__(self, transaction_ref: str, charge_id: str, amount_pence: int, payment_date: date,
                 method: PaymentMethod, instalment_number: int) -> None:
        if isinstance(amount_pence, bool) or not isinstance(amount_pence, int) or amount_pence <= 0:
            raise ValidationError("Payment amount must be a whole number of pence greater than zero.")
        if not isinstance(method, PaymentMethod):
            raise ValidationError("Payment method is not recognised.")
        self._transaction_ref = require_text(transaction_ref, "Transaction reference", 30)
        self._charge_id = require_text(charge_id, "Charge ID", 20)
        self._amount_pence = amount_pence
        self._payment_date = require_date(payment_date, "Payment date")
        self._method = method
        self._instalment_number = require_int_in_range(instalment_number, "Instalment number", 1,
                                                       PaymentPlan.MAX_INSTALMENTS)

    @property
    def transaction_ref(self) -> str:
        return self._transaction_ref

    @property
    def charge_id(self) -> str:
        return self._charge_id

    @property
    def amount_pence(self) -> int:
        return self._amount_pence

    @property
    def payment_date(self) -> date:
        return self._payment_date

    @property
    def method(self) -> PaymentMethod:
        return self._method

    @property
    def instalment_number(self) -> int:
        return self._instalment_number

    def summary(self) -> str:
        return (f"{self._transaction_ref} | {self._payment_date.isoformat()} | {format_pence(self._amount_pence)} "
                f"| {self._method.value} | instalment {self._instalment_number}")


class Receipt:
    """A payment confirmation (FR-F5). ``lines`` hold the holder, charge and payment details."""

    def __init__(self, receipt_number: str, payment: Payment, issued_on: date, lines: list[str]) -> None:
        if not isinstance(payment, Payment):
            raise ValidationError("A receipt needs a payment.")
        self._receipt_number = require_text(receipt_number, "Receipt number", 20)
        self._payment = payment
        self._issued_on = require_date(issued_on, "Issue date")
        self._lines = list(lines)

    @property
    def receipt_number(self) -> str:
        return self._receipt_number

    @property
    def payment(self) -> Payment:
        return self._payment

    @property
    def issued_on(self) -> date:
        return self._issued_on

    @property
    def lines(self) -> list[str]:
        return list(self._lines)

    def render(self) -> str:
        """Return the receipt as printable text."""
        border = "=" * 46
        header = [border, "GREENROOTS COMMUNITY ASSOCIATION".center(46), "Payment Receipt".center(46), border,
                  f"Receipt no.:  {self._receipt_number}", f"Issued on:    {self._issued_on.isoformat()}"]
        footer = [border, "Thank you for supporting your allotment site.".center(46), border]
        return "\n".join(header + ["-" * 46] + self._lines + footer)
