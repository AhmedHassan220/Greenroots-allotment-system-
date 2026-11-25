"""Payments, instalment plans and receipts (requirement (f))."""

import random
from datetime import date

from greenroots.common.errors import NotFoundError, PaymentError, ValidationError
from greenroots.common.validators import parse_enum, require_date
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.business.charge_service import ChargeService
from greenroots.business.receipts import ReceiptBuilder
from greenroots.models.enums import PaymentMethod
from greenroots.models.payment import InstalmentPlan, OneOffPlan, Payment, PaymentPlan, Receipt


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

    @staticmethod
    def make_plan(instalments: int) -> PaymentPlan:
        """1 -> one-off payment, 2 to 4 -> instalment plan (BR-10)."""
        return OneOffPlan() if str(instalments).strip() == "1" else InstalmentPlan(instalments)

    def set_plan(self, charge_id: str, instalments: int):
        charge = self._charges.get(charge_id)
        charge.set_payment_plan(self.make_plan(instalments))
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
        receipt = (ReceiptBuilder(self._ids.next_id("RC"))
                   .for_payment(payment)
                   .with_charge(charge)
                   .with_holder(charge.allocation.plot_holder)
                   .issued_on(self._today())
                   .build())
        self._receipts.add(receipt.receipt_number, receipt)
        return receipt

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
