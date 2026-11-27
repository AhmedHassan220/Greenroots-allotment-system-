"""Reports screen: management information for site managers (brief requirement (g),
FR-G1 to FR-G6). Every figure comes from the ReportService through the facade."""

import tkinter as tk
from tkinter import ttk

from greenroots.business.facade import (ALLOCATIONS_CHANGED, ANNOUNCEMENTS_CHANGED, HOLDERS_CHANGED,
                                        PAYMENTS_CHANGED, SITES_CHANGED)
from greenroots.common.money import format_pence
from greenroots.presentation.base_view import BaseView
from greenroots.presentation.widgets import PAD, DataTable, choice, id_from_choice

ALL_SITES = "(all sites)"
ALL_HOLDERS = "(all plot holders)"

KPI_CARDS = [  # (key in system_overview(), label, is money)
    ("sites", "Sites", False), ("plots", "Plots", False), ("occupied", "Occupied", False),
    ("available", "Available", False), ("unavailable", "Unavailable", False),
    ("occupancy_rate", "Occupancy", False), ("plot_holders", "Plot holders", False),
    ("active_allocations", "Active allocations", False), ("charged_pence", "Charged", True),
    ("paid_pence", "Paid", True), ("outstanding_pence", "Outstanding", True),
]


class ReportsView(BaseView):
    key = "reports"
    title = "Reports"
    events = (SITES_CHANGED, HOLDERS_CHANGED, ALLOCATIONS_CHANGED, PAYMENTS_CHANGED, ANNOUNCEMENTS_CHANGED)

    def build(self) -> None:
        self.tabs = ttk.Notebook(self.frame)
        self.tabs.pack(fill="both", expand=True)
        self._build_overview()
        self.occupancy_site, self.occupancy_table, self.occupancy_caption = self._report_tab(
            "Occupancy", "Site:", [
                ("plot", "Plot", 70), ("site", "Site", 200), ("location", "Location", 150),
                ("size", "Size (m²)", 80, "e"), ("status", "Status", 100), ("holder", "Plot holder", 170),
                ("allocation", "Allocation", 90)])
        self.balances_table, self.balances_caption = self._simple_tab("Outstanding balances", [
            ("id", "Holder ID", 90), ("name", "Name", 200), ("membership", "Membership", 130),
            ("owed", "Outstanding", 110, "e")])
        self.history_holder, self.history_table, self.history_caption = self._report_tab(
            "Payment history", "Plot holder:", [
                ("ref", "Transaction", 110), ("date", "Date", 95), ("holder", "Plot holder", 170),
                ("charge", "Charge", 80), ("amount", "Amount", 90, "e"), ("method", "Method", 110),
                ("instalment", "Instalment", 80, "center")])
        self.charges_site, self.charges_table, self.charges_caption = self._report_tab(
            "Charges", "Site:", [
                ("id", "Charge", 80), ("year", "Year", 55, "center"), ("holder", "Plot holder", 160),
                ("plot", "Plot", 70), ("total", "Total", 85, "e"), ("paid", "Paid", 85, "e"),
                ("owed", "Outstanding", 95, "e"), ("status", "Status", 80), ("plan", "Payment plan", 120)])
        self._build_site_summary()

    def _build_overview(self) -> None:
        tab = ttk.Frame(self.tabs, padding=PAD * 2)
        self.tabs.add(tab, text="Overview")
        cards = ttk.Frame(tab)
        cards.pack(fill="x")
        self.kpi_labels = {}
        for index, (key, label, _money) in enumerate(KPI_CARDS):
            card = ttk.Frame(cards, style="Card.TFrame", padding=(12, 8))
            card.grid(row=index // 6, column=index % 6, sticky="nsew", padx=(0, PAD), pady=(0, PAD))
            ttk.Label(card, text=label, style="CardTitle.TLabel").pack(anchor="w")
            self.kpi_labels[key] = ttk.Label(card, style="CardValue.TLabel")
            self.kpi_labels[key].pack(anchor="w")
        for column in range(6):
            cards.columnconfigure(column, weight=1, uniform="cards")
        ttk.Label(tab, text="Sites", style="Section.TLabel").pack(anchor="w", pady=(PAD * 2, PAD))
        self.sites_table = DataTable(tab, [
            ("id", "ID", 70), ("name", "Site", 200), ("manager", "Site manager", 150),
            ("plots", "Plots", 60, "center"), ("area", "Area (m²)", 90, "e"),
            ("occupancy", "Occupancy", 90, "e"), ("holders", "Plot holders", 90, "center"),
            ("owed", "Outstanding", 100, "e")], height=6)
        self.sites_table.pack(fill="both", expand=True)

    def _report_tab(self, title: str, filter_label: str, columns):
        """A tab with a filter combobox above a table. Returns (combobox, table, caption)."""
        tab = ttk.Frame(self.tabs, padding=PAD)
        self.tabs.add(tab, text=title)
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, PAD))
        ttk.Label(top, text=filter_label).pack(side="left")
        combo = ttk.Combobox(top, state="readonly", width=40)
        combo.pack(side="left", padx=PAD)
        combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        caption = ttk.Label(tab, style="Caption.TLabel")
        caption.pack(fill="x")
        table = DataTable(tab, columns, height=16)
        table.pack(fill="both", expand=True)
        return combo, table, caption

    def _simple_tab(self, title: str, columns):
        tab = ttk.Frame(self.tabs, padding=PAD)
        self.tabs.add(tab, text=title)
        caption = ttk.Label(tab, style="Caption.TLabel")
        caption.pack(fill="x")
        table = DataTable(tab, columns, height=18)
        table.pack(fill="both", expand=True)
        return table, caption

    def _build_site_summary(self) -> None:
        tab = ttk.Frame(self.tabs, padding=PAD)
        self.tabs.add(tab, text="Site summary")
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, PAD))
        ttk.Label(top, text="Site:").pack(side="left")
        self.summary_site = ttk.Combobox(top, state="readonly", width=40)
        self.summary_site.pack(side="left", padx=PAD)
        self.summary_site.bind("<<ComboboxSelected>>", lambda _event: self._refresh_site_summary())
        self.summary_text = tk.Text(tab, height=20, wrap="word", font="TkFixedFont", relief="solid",
                                    borderwidth=1, padx=8, pady=8)
        self.summary_text.pack(fill="both", expand=True)

    # ============================================================= refresh
    def refresh(self) -> None:
        site_choices = [choice(s.site_id, s.name) for s in self.facade.list_sites()]
        holder_choices = [choice(h.person_id, h.full_name) for h in self.facade.list_plot_holders()]
        _set_choices(self.occupancy_site, [ALL_SITES] + site_choices)
        _set_choices(self.charges_site, [ALL_SITES] + site_choices)
        _set_choices(self.history_holder, [ALL_HOLDERS] + holder_choices)
        _set_choices(self.summary_site, site_choices)
        self._refresh_overview()
        self._refresh_occupancy()
        self._refresh_balances()
        self._refresh_history()
        self._refresh_charges()
        self._refresh_site_summary()

    def _refresh_overview(self) -> None:
        overview = self.facade.system_overview()
        for key, _label, money in KPI_CARDS:
            value = overview[key]
            text = format_pence(value) if money else f"{value}%" if key == "occupancy_rate" else str(value)
            self.kpi_labels[key].configure(text=text)
        rows = []
        for site in self.facade.list_sites():
            summary = self.facade.site_summary(site.site_id)
            rows.append((site.site_id, (site.site_id, summary["name"], summary["manager"], summary["plots"],
                                        f"{summary['total_area_m2']:g}", f"{summary['occupancy_rate']}%",
                                        len(summary["plot_holders"]), format_pence(summary["outstanding_pence"]))))
        self.sites_table.load(rows)

    def _refresh_occupancy(self) -> None:
        site_id = id_from_choice(self.occupancy_site.get()) or None
        rows = self.facade.occupancy_report(site_id)
        self.occupancy_table.load([(r["plot_id"], (r["plot_id"], r["site"], r["location"], f"{r['size_m2']:g}",
                                                   r["status"], r["holder"], r["allocation_id"])) for r in rows])
        figures = self.facade.site_summary(site_id) if site_id else self.facade.system_overview()
        self.occupancy_caption.configure(text=f"{len(rows)} plot(s); occupancy {figures['occupancy_rate']}%.")

    def _refresh_balances(self) -> None:
        rows = self.facade.outstanding_balances()
        self.balances_table.load([(r["holder_id"], (r["holder_id"], r["name"], r["membership"],
                                                    format_pence(r["outstanding_pence"]))) for r in rows])
        total = sum(r["outstanding_pence"] for r in rows)
        self.balances_caption.configure(text=f"{len(rows)} plot holder(s) owe a total of {format_pence(total)} "
                                             "(largest balance first).")

    def _refresh_history(self) -> None:
        rows = self.facade.payment_history(id_from_choice(self.history_holder.get()) or None)
        self.history_table.load([(r["transaction_ref"], (r["transaction_ref"], r["date"], r["holder"], r["charge_id"],
                                                         format_pence(r["amount_pence"]), r["method"],
                                                         r["instalment"])) for r in rows])
        total = sum(r["amount_pence"] for r in rows)
        self.history_caption.configure(text=f"{len(rows)} payment(s) totalling {format_pence(total)} "
                                            "(oldest first).")

    def _refresh_charges(self) -> None:
        rows = self.facade.charges_report(id_from_choice(self.charges_site.get()) or None)
        self.charges_table.load([(r["charge_id"], (r["charge_id"], r["year"], r["holder"], r["plot_id"],
                                                   format_pence(r["total_pence"]), format_pence(r["paid_pence"]),
                                                   format_pence(r["outstanding_pence"]), r["status"], r["plan"]))
                                 for r in rows])
        owed = sum(r["outstanding_pence"] for r in rows)
        self.charges_caption.configure(text=f"{len(rows)} charge(s); outstanding {format_pence(owed)}.")

    def _refresh_site_summary(self) -> None:
        site_id = id_from_choice(self.summary_site.get())
        text = site_summary_text(self.facade.site_summary(site_id)) if site_id else "Add a site to see its summary."
        self.summary_text.configure(state="normal")
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", text)
        self.summary_text.configure(state="disabled")


def _set_choices(combo: ttk.Combobox, values: list[str]) -> None:
    """Update a filter's options, keeping the current choice if it still exists."""
    current = combo.get()
    combo.configure(values=values)
    combo.set(current if current in values else (values[0] if values else ""))


def site_summary_text(summary: dict) -> str:
    """Format the site summary (FR-G6) as plain text."""
    status = ", ".join(f"{name} {count}" for name, count in summary["plot_status"].items())
    lines = [f"{summary['name']}  ({summary['site_id']})", f"Location:     {summary['location']}",
             f"Site manager: {summary['manager']}",
             f"Facilities:   {', '.join(summary['facilities']) or 'none'}", "",
             f"Plots:        {summary['plots']}  (total area {summary['total_area_m2']:g} m²)",
             f"Plot status:  {status}",
             f"Occupancy:    {summary['occupancy_rate']}%",
             f"Plot holders: {', '.join(summary['plot_holders']) or 'none'}", "",
             f"Charged:      {format_pence(summary['charged_pence'])}",
             f"Paid:         {format_pence(summary['paid_pence'])}",
             f"Outstanding:  {format_pence(summary['outstanding_pence'])}", "", "Latest announcements:"]
    lines += [f"  {line}" for line in summary["announcements"]] or ["  none"]
    return "\n".join(lines)
