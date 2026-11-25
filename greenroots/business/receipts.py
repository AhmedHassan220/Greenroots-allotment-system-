"""Builder pattern for receipts: a receipt combines payment, charge and holder
details, so it is assembled step by step and validated in ``build``."""

from datetime import date

from greenroots.common.errors import ValidationError
from greenroots.common.money import format_pence
from greenroots.models.charge import MaintenanceCharge
from greenroots.models.payment import Payment, Receipt
from greenroots.models.plot_holder import PlotHolder


class ReceiptBuilder:
    """Usage: ReceiptBuilder("RC-0001").for_payment(p).with_charge(c).with_holder(h).issued_on(d).build()"""

    def __init__(self, receipt_number: str) -> None:
        self._number = receipt_number
        self._payment: Payment | None = None
        self._charge: MaintenanceCharge | None = None
        self._holder: PlotHolder | None = None
        self._issued_on: date | None = None

    def for_payment(self, payment: Payment) -> "ReceiptBuilder":
        self._payment = payment
        return self

    def with_charge(self, charge: MaintenanceCharge) -> "ReceiptBuilder":
        self._charge = charge
        return self

    def with_holder(self, holder: PlotHolder) -> "ReceiptBuilder":
        self._holder = holder
        return self

    def issued_on(self, when: date) -> "ReceiptBuilder":
        self._issued_on = when
        return self

    def build(self) -> Receipt:
        if self._payment is None:
            raise ValidationError("A receipt cannot be built without a payment.")
        payment = self._payment
        lines = []
        if self._holder is not None:
            lines += [f"Plot holder:  {self._holder.full_name} ({self._holder.person_id})",
                      f"Membership:   {self._holder.membership_label()}"]
        if self._charge is not None:
            plot = self._charge.allocation.plot
            lines += [f"Plot:         {plot.plot_id} - {plot.location}",
                      f"Charge:       {self._charge.charge_id} ({self._charge.charge_year} maintenance)",
                      f"Arrangement:  {self._charge.payment_plan.describe()}"]
        lines += ["-" * 46,
                  f"Transaction:  {payment.transaction_ref}",
                  f"Date paid:    {payment.payment_date.isoformat()}",
                  f"Method:       {payment.method.value}",
                  f"Instalment:   {payment.instalment_number}",
                  f"AMOUNT PAID:  {format_pence(payment.amount_pence)}"]
        if self._charge is not None:
            lines += [f"Total charge: {format_pence(self._charge.total_pence())}",
                      f"Paid to date: {format_pence(self._charge.paid_pence())}",
                      f"Outstanding:  {format_pence(self._charge.outstanding_pence())}",
                      f"Status:       {self._charge.status().value}"]
        return Receipt(self._number, payment, self._issued_on or payment.payment_date, lines)
