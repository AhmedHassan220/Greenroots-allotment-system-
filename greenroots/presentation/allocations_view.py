"""Allocations screen: allocate plots, change, transfer, end or delete allocations
(brief requirement (d), FR-D1 to FR-D5). The rules BR-01 to BR-05 and BR-13 are
checked by the business layer; this screen only shows its messages."""

import tkinter as tk
from tkinter import ttk

from greenroots.business.facade import ALLOCATIONS_CHANGED, HOLDERS_CHANGED, SITES_CHANGED
from greenroots.common.money import format_pence
from greenroots.models.enums import PlotStatus
from greenroots.presentation.base_view import BaseView
from greenroots.presentation.widgets import PAD, DataTable, Field, choice, chosen_id, toolbar


class AllocationsView(BaseView):
    key = "allocations"
    title = "Allocations"
    events = (ALLOCATIONS_CHANGED, HOLDERS_CHANGED, SITES_CHANGED)

    def build(self) -> None:
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=(0, PAD))
        toolbar(top, [("Allocate plot…", self.allocate), ("Change start date…", self.change_date),
                      ("Transfer to another plot…", self.transfer), ("End allocation…", self.end),
                      ("Delete (entered by mistake)", self.delete)]).pack(side="left")
        self.active_only = tk.BooleanVar(self.frame, value=False)
        ttk.Checkbutton(top, text="Active only", variable=self.active_only,
                        command=self.refresh).pack(side="right")
        self.caption = ttk.Label(self.frame, style="Caption.TLabel")
        self.caption.pack(fill="x")
        self.table = DataTable(self.frame, [
            ("id", "ID", 80), ("holder", "Plot holder", 160), ("membership", "Membership", 120),
            ("plot", "Plot", 70), ("site", "Site", 190), ("location", "Location", 130),
            ("start", "Start date", 95), ("end", "End date", 95), ("status", "Status", 70)], height=18)
        self.table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        sites = {site.site_id: site.name for site in self.facade.list_sites()}
        allocations = self.facade.list_allocations(active_only=self.active_only.get())
        self.table.load([(a.allocation_id, (
            a.allocation_id, a.plot_holder.full_name, a.plot_holder.membership_type().value, a.plot.plot_id,
            sites.get(a.plot.site_id, "(removed)"), a.plot.location, a.start_date.isoformat(),
            a.end_date.isoformat() if a.end_date else "", a.status.value)) for a in allocations])
        active = len(self.facade.list_allocations(active_only=True))
        available = len(self.facade.list_plots(status=PlotStatus.AVAILABLE))
        self.caption.configure(text=f"{active} active allocation(s). {available} plot(s) available to allocate. "
                                    "Ended allocations are kept as history.")

    # ------------------------------------------------------------- choices
    def _holder_choices(self) -> list[str]:
        return [choice(h.person_id, f"{h.full_name} ({h.membership_type().value})")
                for h in self.facade.list_plot_holders()]

    def _available_plot_choices(self) -> list[str]:
        sites = {site.site_id: site.name for site in self.facade.list_sites()}
        return [choice(p.plot_id, f"{sites[p.site_id]}, {p.location} ({p.size_m2:g} m²)")
                for p in self.facade.list_plots(status=PlotStatus.AVAILABLE)]

    # ============================================================= actions
    def allocate(self):
        plots = self._available_plot_choices()
        if not plots:
            self.show_info("There are no available plots to allocate.")
            return None
        fields = [Field("holder", "Plot holder", "combo", self._holder_choices()),
                  Field("plot", "Available plot", "combo", plots),
                  Field("start", "Start date", initial=self.facade.today().isoformat(),
                        hint="YYYY-MM-DD, no more than 30 days ahead.")]

        def submit(values):
            return self.facade.allocate_plot(chosen_id(values["holder"], "a plot holder"),
                                             chosen_id(values["plot"], "a plot"), values["start"])

        def success(result):
            allocation, charge = result
            self.table.select(allocation.allocation_id)
            breakdown = "\n".join(f"  {label}: {format_pence(pence)}" for label, pence in charge.breakdown.lines())
            self.show_info(f"Plot {allocation.plot.plot_id} allocated to {allocation.plot_holder.full_name} "
                           f"({allocation.allocation_id}).\n\nAnnual maintenance charge {charge.charge_id}:\n"
                           f"{breakdown}")
        return self.open_form("Allocate a plot", fields, submit, success, submit_text="Allocate")

    def change_date(self):
        allocation = self._selected_allocation()
        if allocation is None:
            return None
        fields = [Field("info", "Allocation", "label", initial=_describe(allocation)),
                  Field("start", "New start date", initial=allocation.start_date.isoformat(), hint="YYYY-MM-DD")]
        return self.open_form("Change start date", fields, lambda v: self.facade.change_allocation_date(
            allocation.allocation_id, v["start"]))

    def transfer(self):
        allocation = self._selected_allocation()
        if allocation is None:
            return None
        plots = self._available_plot_choices()
        if not plots:
            self.show_info("There are no available plots to transfer to.")
            return None
        fields = [Field("info", "Allocation", "label", initial=_describe(allocation)),
                  Field("plot", "Move to plot", "combo", plots)]
        return self.open_form("Transfer to another plot", fields, lambda v: self.facade.transfer_allocation(
            allocation.allocation_id, chosen_id(v["plot"], "the new plot")), submit_text="Transfer")

    def end(self):
        allocation = self._selected_allocation()
        if allocation is None:
            return None
        fields = [Field("info", "Allocation", "label", initial=_describe(allocation)),
                  Field("end", "End date", initial=self.facade.today().isoformat(),
                        hint="YYYY-MM-DD, today or earlier. The plot becomes available.")]
        return self.open_form("End allocation", fields, lambda v: self.facade.end_allocation(
            allocation.allocation_id, v["end"]), submit_text="End allocation")

    def delete(self):
        allocation_id = self.selected(self.table, "an allocation")
        if allocation_id and self.confirm(f"Delete allocation {allocation_id}? Use this only for an allocation "
                                          "entered by mistake; its unpaid charge is deleted too. "
                                          "To finish a real allocation, use End allocation instead."):
            return self.run_action(self.facade.delete_allocation, allocation_id)
        return None

    def _selected_allocation(self):
        allocation_id = self.selected(self.table, "an allocation")
        return self.facade.get_allocation(allocation_id) if allocation_id else None


def _describe(allocation) -> str:
    return (f"{allocation.allocation_id}: plot {allocation.plot.plot_id} ({allocation.plot.location}) held by "
            f"{allocation.plot_holder.full_name} since {allocation.start_date.isoformat()}")
