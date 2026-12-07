"""Charges & Payments screen: annual maintenance charges, payment plans, payments and
receipts (brief requirements (e) and (f), FR-E1 to FR-E4 and FR-F1 to FR-F5)."""

import tkinter as tk
from tkinter import ttk

from greenroots.business.facade import ALLOCATIONS_CHANGED, HOLDERS_CHANGED, PAYMENTS_CHANGED
from greenroots.common.money import format_pence, pounds_to_pence
from greenroots.models.enums import PaymentMethod
from greenroots.presentation.base_view import BaseView
from greenroots.presentation.widgets import PAD, DataTable, Field, toolbar

PLAN_CHOICES = ["1 (pay in full)", "2 instalments", "3 instalments", "4 instalments"]


class PaymentsView(BaseView):
    key = "payments"
    title = "Charges & Payments"
    events = (PAYMENTS_CHANGED, ALLOCATIONS_CHANGED, HOLDERS_CHANGED)

    def build(self) -> None:
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=3)
        self.frame.rowconfigure(1, weight=2)

        charges_box = ttk.LabelFrame(self.frame, text="Annual maintenance charges", padding=PAD)
        charges_box.grid(row=0, column=0, sticky="nsew")
        top = ttk.Frame(charges_box)
        top.pack(fill="x", pady=(0, PAD))
        toolbar(top, [("Record payment…", self.record_payment), ("Set payment plan…", self.set_plan),
                      ("View breakdown…", self.view_breakdown)]).pack(side="left")
        self.unpaid_only = tk.BooleanVar(self.frame, value=False)
        ttk.Checkbutton(top, text="Unpaid only", variable=self.unpaid_only, command=self.refresh).pack(side="right")
        self.charges_caption = ttk.Label(charges_box, style="Caption.TLabel")
        self.charges_caption.pack(fill="x")
        self.charges_table = DataTable(charges_box, [
            ("id", "Charge", 80), ("year", "Year", 55, "center"), ("holder", "Plot holder", 150),
            ("plot", "Plot", 70), ("total", "Total", 85, "e"), ("paid", "Paid", 85, "e"),
            ("owed", "Outstanding", 95, "e"), ("status", "Status", 80), ("plan", "Payment plan", 120),
            ("next", "Next payment", 95, "e")], height=8, on_select=self.refresh_payments,
            on_double_click=self.view_breakdown)
        self.charges_table.pack(fill="both", expand=True)

        payments_box = ttk.LabelFrame(self.frame, text="Payments", padding=PAD)
        payments_box.grid(row=1, column=0, sticky="nsew", pady=(PAD * 2, 0))
        top = ttk.Frame(payments_box)
        top.pack(fill="x", pady=(0, PAD))
        toolbar(top, [("View receipt…", self.view_receipt)]).pack(side="left")
        ttk.Button(top, text="Show all payments", style="Secondary.TButton",
                   command=self.show_all_payments).pack(side="right")
        self.payments_caption = ttk.Label(payments_box, style="Caption.TLabel")
        self.payments_caption.pack(fill="x")
        self.payments_table = DataTable(payments_box, [
            ("ref", "Transaction", 110), ("date", "Date", 95), ("holder", "Plot holder", 160),
            ("charge", "Charge", 80), ("amount", "Amount", 90, "e"), ("method", "Method", 110),
            ("instalment", "Instalment", 80, "center")], height=6, on_double_click=self.view_receipt)
        self.payments_table.pack(fill="both", expand=True)

    # ============================================================= refresh
    def refresh(self) -> None:
        charges = self.facade.list_charges(unpaid_only=self.unpaid_only.get())
        self.charges_table.load([(c.charge_id, (
            c.charge_id, c.charge_year, c.allocation.plot_holder.full_name, c.allocation.plot.plot_id,
            format_pence(c.total_pence()), format_pence(c.paid_pence()), format_pence(c.outstanding_pence()),
            c.status().value, c.payment_plan.describe(),
            format_pence(c.next_due_pence()) if not c.is_paid() else "-")) for c in charges])
        outstanding = self.facade.system_overview()["outstanding_pence"]
        self.charges_caption.configure(text=f"{len(charges)} charge(s) shown. Total outstanding: "
                                            f"{format_pence(outstanding)}. Select a charge to see its payments.")
        self.refresh_payments()

    def refresh_payments(self) -> None:
        charge_id = self.charges_table.selected_id()
        rows = [row for row in self.facade.payment_history() if not charge_id or row["charge_id"] == charge_id]
        self.payments_table.load([(row["transaction_ref"], (
            row["transaction_ref"], row["date"], row["holder"], row["charge_id"], format_pence(row["amount_pence"]),
            row["method"], row["instalment"])) for row in rows])
        where = f"for charge {charge_id}" if charge_id else "for all charges"
        self.payments_caption.configure(text=f"{len(rows)} payment(s) {where}. Double-click a payment to see "
                                             "its receipt.")

    def show_all_payments(self) -> None:
        self.charges_table.tree.selection_remove(*self.charges_table.tree.selection())
        self.refresh_payments()

    # ============================================================= actions
    def _selected_charge(self):
        charge_id = self.selected(self.charges_table, "a charge")
        return self.facade.get_charge(charge_id) if charge_id else None

    def record_payment(self):
        charge = self._selected_charge()
        if charge is None:
            return None
        if charge.is_paid():
            self.show_info(f"Charge {charge.charge_id} is already fully paid.")
            return None
        number = charge.next_instalment_number()
        count = charge.payment_plan.instalment_count()
        summary = (f"{charge.charge_id} for {charge.allocation.plot_holder.full_name}, plot "
                   f"{charge.allocation.plot.plot_id}. Outstanding {format_pence(charge.outstanding_pence())}.")
        fields = [Field("charge", "Charge", "label", initial=summary),
                  Field("method", "Payment method", "combo", [m.value for m in PaymentMethod],
                        PaymentMethod.CARD.value),
                  Field("amount", "Amount (£)", initial=f"{charge.next_due_pence() / 100:.2f}",
                        hint=f"Payment {number} of {count} ({charge.payment_plan.describe()}) must be exactly "
                             f"{format_pence(charge.next_due_pence())}."),
                  Field("date", "Payment date", initial=self.facade.today().isoformat(), hint="YYYY-MM-DD")]

        def submit(values):
            return self.facade.record_payment(charge.charge_id, values["method"], pounds_to_pence(values["amount"]),
                                              values["date"])
        return self.open_form("Record payment", fields, submit,
                              on_success=lambda receipt: self.show_text(f"Receipt {receipt.receipt_number}",
                                                                        receipt.render()),
                              submit_text="Take payment")

    def set_plan(self):
        charge = self._selected_charge()
        if charge is None:
            return None
        current = PLAN_CHOICES[charge.payment_plan.instalment_count() - 1]
        fields = [Field("charge", "Charge", "label",
                        initial=f"{charge.charge_id}: {format_pence(charge.total_pence())} for "
                                f"{charge.allocation.plot_holder.full_name}"),
                  Field("plan", "Number of payments", "combo", PLAN_CHOICES, current,
                        hint="The plan cannot change after the first payment.")]

        def success(updated):
            schedule = ", ".join(format_pence(p) for p in updated.instalment_schedule())
            self.show_info(f"Payment plan for {updated.charge_id}: {updated.payment_plan.describe()}.\n"
                           f"Payments due: {schedule}")
        return self.open_form("Set payment plan", fields,
                              lambda v: self.facade.set_payment_plan(charge.charge_id, v["plan"].split()[0]), success)

    def view_breakdown(self):
        charge = self._selected_charge()
        if charge is None:
            return None
        return self.show_text(f"Charge {charge.charge_id}", charge_text(charge))

    def view_receipt(self):
        ref = self.selected(self.payments_table, "a payment")
        if not ref:
            return None
        receipt = self.run_action(self.facade.receipt_for_transaction, ref)
        return self.show_text(f"Receipt {receipt.receipt_number}", receipt.render()) if receipt else None


def charge_text(charge) -> str:
    """Breakdown, payment plan and payments of a charge (FR-E3) for a TextDialog."""
    allocation = charge.allocation
    lines = [f"Maintenance charge {charge.charge_id} ({charge.charge_year})",
             f"Plot holder: {allocation.plot_holder.full_name} ({allocation.plot_holder.membership_label()})",
             f"Plot:        {allocation.plot.plot_id}, {allocation.plot.location}, {allocation.plot.size_m2:g} m²",
             "", "Breakdown:"]
    lines += [f"  {label:<24}{format_pence(pence):>12}" for label, pence in charge.breakdown.lines()]
    lines += ["", f"Payment plan: {charge.payment_plan.describe()}",
              "Schedule:     " + ", ".join(format_pence(p) for p in charge.instalment_schedule()),
              f"Paid:         {format_pence(charge.paid_pence())}",
              f"Outstanding:  {format_pence(charge.outstanding_pence())}  [{charge.status().value}]", "", "Payments:"]
    lines += [f"  {p.summary()}" for p in charge.payments] or ["  none yet"]
    return "\n".join(lines)
