"""Plot Holders screen: register, search, update and remove plot holders
(brief requirement (c), FR-C1 to FR-C4)."""

import tkinter as tk
from tkinter import ttk

from greenroots.business.facade import ALLOCATIONS_CHANGED, HOLDERS_CHANGED, PAYMENTS_CHANGED
from greenroots.common.money import format_pence
from greenroots.models.enums import MembershipType
from greenroots.presentation.base_view import BaseView
from greenroots.presentation.widgets import PAD, DataTable, Field, toolbar

ALL = "All"


class PlotHoldersView(BaseView):
    key = "holders"
    title = "Plot Holders"
    events = (HOLDERS_CHANGED, ALLOCATIONS_CHANGED, PAYMENTS_CHANGED)

    def build(self) -> None:
        search_bar = ttk.Frame(self.frame)
        search_bar.pack(fill="x", pady=(0, PAD))
        ttk.Label(search_bar, text="Search (name, email or ID):").pack(side="left")
        self.search_text = tk.StringVar(self.frame)
        search_entry = ttk.Entry(search_bar, textvariable=self.search_text, width=30)
        search_entry.pack(side="left", padx=PAD)
        search_entry.bind("<KeyRelease>", lambda _event: self.refresh())
        ttk.Label(search_bar, text="Membership:").pack(side="left", padx=(PAD * 2, 0))
        self.membership_filter = ttk.Combobox(search_bar, values=[ALL] + [m.value for m in MembershipType],
                                              state="readonly", width=14)
        self.membership_filter.set(ALL)
        self.membership_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        self.membership_filter.pack(side="left", padx=PAD)
        ttk.Button(search_bar, text="Clear", style="Secondary.TButton", command=self.clear_filters).pack(side="left")

        toolbar(self.frame, [("Register plot holder…", self.register_holder), ("Edit…", self.edit_holder),
                             ("Remove", self.remove_holder),
                             ("View details…", self.view_details)]).pack(fill="x", pady=(0, PAD))
        self.caption = ttk.Label(self.frame, style="Caption.TLabel")
        self.caption.pack(fill="x")
        self.table = DataTable(self.frame, [
            ("id", "ID", 70), ("name", "Name", 170), ("membership", "Membership", 110),
            ("email", "Email", 220), ("phone", "Phone", 110), ("plots", "Active plots", 90, "center"),
            ("owed", "Outstanding", 100, "e")], height=18, on_double_click=self.view_details)
        self.table.pack(fill="both", expand=True)

    def clear_filters(self) -> None:
        self.search_text.set("")
        self.membership_filter.set(ALL)
        self.refresh()

    def refresh(self) -> None:
        holders = self.facade.search_plot_holders(self.search_text.get())
        wanted = self.membership_filter.get()
        if wanted != ALL:
            holders = [h for h in holders if h.membership_type().value == wanted]
        active = {}
        for allocation in self.facade.list_allocations(active_only=True):
            holder_id = allocation.plot_holder.person_id
            active[holder_id] = active.get(holder_id, 0) + 1
        owed = {row["holder_id"]: row["outstanding_pence"] for row in self.facade.outstanding_balances()}
        self.table.load([(h.person_id, (h.person_id, h.full_name, h.membership_label(), h.email, h.phone,
                                        f"{active.get(h.person_id, 0)} of {h.max_active_plots()}",
                                        format_pence(owed.get(h.person_id, 0))))
                         for h in holders])
        total = len(self.facade.list_plot_holders())
        self.caption.configure(text=f"Showing {len(holders)} of {total} plot holders. "
                                    "Standard members may hold 2 plots, concessionary members 1.")

    # ============================================================== actions
    def register_holder(self):
        fields = [Field("membership", "Membership", "combo", [m.value for m in MembershipType],
                        MembershipType.STANDARD.value),
                  Field("name", "Full name"), Field("email", "Email"),
                  Field("phone", "Phone", hint="UK number, for example 07700 900123"),
                  Field("address", "Address"),
                  Field("reason", "Concession reason",
                        hint="Concessionary members only, e.g. senior citizen, student, low income.")]

        def submit(values):
            reason = values["reason"] if values["membership"] == MembershipType.CONCESSIONARY.value else ""
            return self.facade.register_plot_holder(values["membership"], values["name"], values["email"],
                                                    values["phone"], values["address"], reason)
        return self.open_form("Register plot holder", fields, submit,
                              on_success=lambda holder: self.table.select(holder.person_id), submit_text="Register")

    def edit_holder(self):
        holder_id = self.selected(self.table, "a plot holder")
        if not holder_id:
            return None
        holder = self.facade.get_plot_holder(holder_id)
        concessionary = holder.membership_type() is MembershipType.CONCESSIONARY
        fields = [Field("membership", "Membership", "label", initial=holder.membership_label()),
                  Field("name", "Full name", initial=holder.full_name),
                  Field("email", "Email", initial=holder.email), Field("phone", "Phone", initial=holder.phone),
                  Field("address", "Address", initial=holder.address)]
        if concessionary:
            fields.append(Field("reason", "Concession reason", initial=holder.concession_reason))

        def submit(values):
            return self.facade.update_plot_holder(holder_id, values["name"], values["email"], values["phone"],
                                                  values["address"], values["reason"] if concessionary else None)
        return self.open_form(f"Edit plot holder {holder_id}", fields, submit)

    def remove_holder(self):
        holder_id = self.selected(self.table, "a plot holder")
        if holder_id and self.confirm(f"Remove plot holder {holder_id}? A holder who still has a plot "
                                      "or owes money cannot be removed."):
            return self.run_action(self.facade.remove_plot_holder, holder_id)
        return None

    def view_details(self):
        holder_id = self.selected(self.table, "a plot holder")
        if not holder_id:
            return None
        return self.show_text(f"Plot holder {holder_id}", holder_report_text(self.facade.plot_holder_report(holder_id)))


def holder_report_text(report: dict) -> str:
    """Format the plot holder report (FR-G3) for a TextDialog."""
    lines = [f"{report['name']}  ({report['holder_id']})", "",
             f"Membership:   {report['membership']}  (up to {report['max_plots']} plot(s))",
             f"Email:        {report['email']}",
             f"Phone:        {report['phone']}",
             f"Address:      {report['address']}",
             f"Outstanding:  {format_pence(report['outstanding_pence'])}", "", "Allocations:"]
    for a in report["allocations"]:
        ended = f" to {a['end_date']}" if a["end_date"] else ""
        lines.append(f"  {a['allocation_id']}  plot {a['plot_id']}  {a['status']}  from {a['start_date']}{ended}")
    if not report["allocations"]:
        lines.append("  none")
    return "\n".join(lines)
