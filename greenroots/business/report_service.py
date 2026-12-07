"""Management information for site managers (requirement (g), FR-G1 to FR-G6).

Reports return plain dictionaries and lists so the presentation layer can show
them in tables or charts without knowing how they were calculated.
"""

from greenroots.business.allocation_service import AllocationService
from greenroots.business.announcement_service import AnnouncementService
from greenroots.business.charge_service import ChargeService
from greenroots.business.payment_service import PaymentService
from greenroots.business.plot_holder_service import PlotHolderService
from greenroots.business.site_service import SiteService
from greenroots.common.money import pence_to_pounds_text
from greenroots.models.enums import PlotStatus


def rows_for_csv(rows: list[dict]) -> list[dict]:
    """Prepare report rows for a CSV file: every ``*_pence`` column becomes a ``*_gbp`` column
    with a plain decimal number (e.g. ``total_gbp = 115.00``), which spreadsheets can add up."""
    prepared = []
    for row in rows:
        clean = {}
        for key, value in row.items():
            if key.endswith("_pence"):
                clean[key[:-len("_pence")] + "_gbp"] = pence_to_pounds_text(value)
            else:
                clean[key] = value
        prepared.append(clean)
    return prepared


class ReportService:
    """Read-only queries across all services. It never changes any data."""

    def __init__(self, sites: SiteService, holders: PlotHolderService, allocations: AllocationService,
                 charges: ChargeService, payments: PaymentService, announcements: AnnouncementService) -> None:
        self._sites = sites
        self._holders = holders
        self._allocations = allocations
        self._charges = charges
        self._payments = payments
        self._announcements = announcements

    @staticmethod
    def _status_counts(plots) -> dict[str, int]:
        counts = {status.value: 0 for status in PlotStatus}
        for plot in plots:
            counts[plot.status.value] += 1
        return counts

    @staticmethod
    def _rate(part: int, whole: int) -> float:
        return round(100 * part / whole, 1) if whole else 0.0

    def system_overview(self) -> dict:
        """FR-G1, FR-G2, FR-G5: headline figures for the whole association."""
        plots = self._sites.list_plots()
        counts = self._status_counts(plots)
        charges = self._charges.list_charges()
        total = sum(c.total_pence() for c in charges)
        paid = sum(c.paid_pence() for c in charges)
        return {
            "sites": len(self._sites.list_sites()),
            "plots": len(plots),
            "occupied": counts[PlotStatus.OCCUPIED.value],
            "available": counts[PlotStatus.AVAILABLE.value],
            "unavailable": counts[PlotStatus.UNAVAILABLE.value],
            "occupancy_rate": self._rate(counts[PlotStatus.OCCUPIED.value], len(plots)),
            "plot_holders": len(self._holders.list_holders()),
            "active_allocations": len(self._allocations.list_allocations(active_only=True)),
            "charged_pence": total,
            "paid_pence": paid,
            "outstanding_pence": total - paid,
        }

    def occupancy(self, site_id: str | None = None) -> list[dict]:
        """FR-G2: one row per plot with its status and current holder."""
        rows = []
        for plot in self._sites.list_plots(site_id):
            allocation = self._allocations.active_for_plot(plot.plot_id)
            rows.append({
                "plot_id": plot.plot_id,
                "site": self._sites.get_site(plot.site_id).name,
                "location": plot.location,
                "size_m2": plot.size_m2,
                "status": plot.status.value,
                "holder": allocation.plot_holder.full_name if allocation else "",
                "allocation_id": allocation.allocation_id if allocation else "",
            })
        return rows

    def plot_holder_details(self, holder_id: str) -> dict:
        """FR-G3: a holder's details, allocations and balances."""
        holder = self._holders.get(holder_id)
        allocations = self._allocations.history_for_holder(holder_id)
        charges = self._charges.charges_for_holder(holder_id)
        return {
            "holder_id": holder.person_id,
            "name": holder.full_name,
            "membership": holder.membership_label(),
            "email": holder.email,
            "phone": holder.phone,
            "address": holder.address,
            "max_plots": holder.max_active_plots(),
            "allocations": [{
                "allocation_id": a.allocation_id, "plot_id": a.plot.plot_id, "status": a.status.value,
                "start_date": a.start_date.isoformat(),
                "end_date": a.end_date.isoformat() if a.end_date else "",
            } for a in allocations],
            "outstanding_pence": sum(c.outstanding_pence() for c in charges),
        }

    def charges_report(self, site_id: str | None = None) -> list[dict]:
        """FR-G4: every charge with its breakdown totals and status."""
        charges = self._charges.charges_for_site(site_id) if site_id else self._charges.list_charges()
        return [{
            "charge_id": c.charge_id, "year": c.charge_year,
            "holder": c.allocation.plot_holder.full_name, "plot_id": c.allocation.plot.plot_id,
            "total_pence": c.total_pence(), "paid_pence": c.paid_pence(),
            "outstanding_pence": c.outstanding_pence(), "status": c.status().value,
            "plan": c.payment_plan.describe(),
        } for c in charges]

    def outstanding_balances(self) -> list[dict]:
        """FR-G5: holders who owe money, largest balance first."""
        rows = []
        for holder in self._holders.list_holders():
            owed = self._charges.outstanding_for_holder(holder.person_id)
            if owed > 0:
                rows.append({"holder_id": holder.person_id, "name": holder.full_name,
                             "membership": holder.membership_label(), "outstanding_pence": owed})
        return sorted(rows, key=lambda r: (-r["outstanding_pence"], r["holder_id"]))

    def payment_history(self, holder_id: str | None = None) -> list[dict]:
        """FR-G4: payments made, oldest first."""
        rows = []
        for payment in self._payments.history(holder_id):
            charge = self._charges.get(payment.charge_id)
            rows.append({"transaction_ref": payment.transaction_ref, "date": payment.payment_date.isoformat(),
                         "holder": charge.allocation.plot_holder.full_name, "charge_id": charge.charge_id,
                         "amount_pence": payment.amount_pence, "method": payment.method.value,
                         "instalment": payment.instalment_number})
        return rows

    def site_summary(self, site_id: str) -> dict:
        """FR-G6: summary information for one site."""
        site = self._sites.get_site(site_id)
        plots = site.list_plots()
        counts = self._status_counts(plots)
        charges = self._charges.charges_for_site(site_id)
        holders = {a.plot_holder.person_id: a.plot_holder.full_name
                   for a in self._allocations.list_allocations(active_only=True) if a.plot.site_id == site_id}
        total = sum(c.total_pence() for c in charges)
        paid = sum(c.paid_pence() for c in charges)
        return {
            "site_id": site.site_id,
            "name": site.name,
            "location": site.location,
            "manager": site.manager.full_name if site.manager else "Not assigned",
            "facilities": [f.name for f in site.list_facilities()],
            "plots": len(plots),
            "total_area_m2": site.total_area_m2(),
            "plot_status": counts,
            "occupancy_rate": self._rate(counts[PlotStatus.OCCUPIED.value], len(plots)),
            "plot_holders": sorted(holders.values()),
            "charged_pence": total,
            "paid_pence": paid,
            "outstanding_pence": total - paid,
            "announcements": [a.summary() for a in self._announcements.for_site(site_id)[:5]],
        }
