"""Payments, instalment plans and receipts (requirement (f))."""

import random
from datetime import date

from greenroots.common.errors import NotFoundError, PaymentError, ValidationError
from greenroots.common.validators import parse_enum, require_date
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.business.charge_service import ChargeService
from greenroots.models.enums import PaymentMethod
from greenroots.common.money import format_pence
from greenroots.models.payment import Payment, PaymentPlan, Receipt


class PaymentProcessor:
    """Simulated payment processing (FR-F3): no bank is contacted.

    ``decline_rate`` is the probability that a card or bank payment is declined;
    it defaults to 0 so the normal behaviour is predictable. Cash and cheques
    are taken in person and are always accepted.
    """

    def __init__(self, decline_rate: float = 0.0, rng: random.Random | None = None) -> None:
        if not 0.0 <= decline_rate <= 1.0:
            raise ValidationError("Decline rate must be between 0 and 1.")
        self._decline_rate = decline_rate
        self._rng = rng if rng is not None else random.Random()

    def process(self, amount_pence: int, method: PaymentMethod) -> bool:
        if amount_pence <= 0:
            return False
        if method in (PaymentMethod.CASH, PaymentMethod.CHEQUE):
            return True
        return self._rng.random() >= self._decline_rate


class PaymentService:
    """Records payments against charges and issues receipts."""

    def __init__(self, charges: ChargeService, receipts: InMemoryRepository, ids: IdGenerator,
                 processor: PaymentProcessor | None = None, today_provider=date.today) -> None:
        self._charges = charges
        self._receipts = receipts
        self._ids = ids
        self._processor = processor if processor is not None else PaymentProcessor()
        self._today = today_provider

    def set_plan(self, charge_id: str, instalments: int):
        """1 = pay in full, 2 to 4 = instalments (BR-10)."""
        charge = self._charges.get(charge_id)
        charge.set_payment_plan(PaymentPlan(instalments))
        return charge

    def record_payment(self, charge_id: str, method, amount_pence: int | None = None,
                       payment_date=None) -> Receipt:
        """Validate, process (simulated) and record a payment, then return its receipt.

        If ``amount_pence`` is omitted the next amount due is paid. The balance and
        status update automatically because they are calculated from the payments (FR-F4).
        """
        charge = self._charges.get(charge_id)
        pay_method = parse_enum(PaymentMethod, method, "Payment method")
        amount = charge.next_due_pence() if amount_pence is None else amount_pence
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise PaymentError("Payment amount must be greater than £0.")
        when = require_date(payment_date, "Payment date") if payment_date is not None else self._today()
        if when > self._today():
            raise ValidationError("Payment date cannot be in the future.")
        if when < charge.allocation.start_date:
            raise ValidationError("Payment date cannot be before the allocation date.")
        charge.check_payment_amount(amount)                     # BR-09/BR-10 before anything changes
        if not self._processor.process(amount, pay_method):
            raise PaymentError("The payment was declined by the payment processor (simulated). Please try again.")
        payment = Payment(self._ids.next_id("TXN", 6), charge.charge_id, amount, when, pay_method,
                          charge.next_instalment_number())
        charge.add_payment(payment)
        receipt = Receipt(self._ids.next_id("RC"), payment, self._today(), self._receipt_lines(charge, payment))
        self._receipts.add(receipt.receipt_number, receipt)
        return receipt

    @staticmethod
    def _receipt_lines(charge, payment: Payment) -> list[str]:
        """The body of a receipt: who paid, for what, and the balance afterwards."""
        holder, plot = charge.allocation.plot_holder, charge.allocation.plot
        return [f"Plot holder:  {holder.full_name} ({holder.person_id})",
                f"Membership:   {holder.membership_label()}",
                f"Plot:         {plot.plot_id} - {plot.location}",
                f"Charge:       {charge.charge_id} ({charge.charge_year} maintenance)",
                f"Arrangement:  {charge.payment_plan.describe()}",
                "-" * 46,
                f"Transaction:  {payment.transaction_ref}",
                f"Date paid:    {payment.payment_date.isoformat()}",
                f"Method:       {payment.method.value}",
                f"Instalment:   {payment.instalment_number}",
                f"AMOUNT PAID:  {format_pence(payment.amount_pence)}",
                f"Total charge: {format_pence(charge.total_pence())}",
                f"Paid to date: {format_pence(charge.paid_pence())}",
                f"Outstanding:  {format_pence(charge.outstanding_pence())}",
                f"Status:       {charge.status().value}"]

    def get_receipt(self, receipt_number: str) -> Receipt:
        return self._receipts.get(receipt_number)

    def receipt_for_transaction(self, transaction_ref: str) -> Receipt:
        receipt = self._receipts.find_first(lambda r: r.payment.transaction_ref == transaction_ref)
        if receipt is None:
            raise NotFoundError(f"No receipt was found for transaction {transaction_ref}.")
        return receipt

    def history(self, holder_id: str | None = None) -> list[Payment]:
        """All payments (optionally for one holder), oldest first."""
        charges = self._charges.charges_for_holder(holder_id) if holder_id else self._charges.list_charges()
        payments = [payment for charge in charges for payment in charge.payments]
        return sorted(payments, key=lambda p: (p.payment_date, p.transaction_ref))
