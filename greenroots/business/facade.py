"""Facade pattern: the single entry point from the presentation layer into the
business layer. It also acts as the GRASP Controller for rules that span
several services, and as the Observer subject that tells the views to refresh.
"""

from datetime import date

from greenroots.common.errors import BusinessRuleError, ValidationError
from greenroots.common.money import format_pence
from greenroots.business.allocation_service import AllocationService
from greenroots.business.announcement_service import AnnouncementService
from greenroots.business.charge_service import ChargeService
from greenroots.business.observer import Observable
from greenroots.business.payment_service import PaymentService
from greenroots.business.plot_holder_service import PlotHolderService
from greenroots.business.report_service import ReportService, rows_for_csv
from greenroots.business.site_service import SiteService
from greenroots.data_access.exporter import DataExporter

# Events sent to observers (views refresh when an event they care about arrives)
SITES_CHANGED = "sites_changed"
HOLDERS_CHANGED = "holders_changed"
ALLOCATIONS_CHANGED = "allocations_changed"
PAYMENTS_CHANGED = "payments_changed"
ANNOUNCEMENTS_CHANGED = "announcements_changed"


class GreenRootsFacade(Observable):
    """Simple interface over the seven services (aggregation: they are injected)."""

    def __init__(self, sites: SiteService, holders: PlotHolderService, allocations: AllocationService,
                 charges: ChargeService, payments: PaymentService, reports: ReportService,
                 announcements: AnnouncementService, today_provider=date.today,
                 exporter: DataExporter | None = None) -> None:
        super().__init__()
        self._exporter = exporter if exporter is not None else DataExporter()
        self._today = today_provider  # the same injected clock as the services, so the GUI's default dates match
        self.sites = sites
        self.holders = holders
        self.allocations = allocations
        self.charges = charges
        self.payments = payments
        self.reports = reports
        self.announcements = announcements

    def today(self) -> date:
        """Today's date from the injected clock (used by the GUI for default dates)."""
        return self._today()

    # ============================================================ managers
    def add_site_manager(self, full_name, email, phone):
        manager = self.sites.add_manager(full_name, email, phone)
        self.notify(SITES_CHANGED)
        return manager

    def update_site_manager(self, manager_id, full_name=None, email=None, phone=None):
        manager = self.sites.update_manager(manager_id, full_name, email, phone)
        self.notify(SITES_CHANGED)
        return manager

    def remove_site_manager(self, manager_id):
        manager = self.sites.remove_manager(manager_id)
        self.notify(SITES_CHANGED)
        return manager

    def list_site_managers(self):
        return self.sites.list_managers()

    # =============================================================== sites
    def add_site(self, name, location, description="", manager_id=None):
        site = self.sites.add_site(name, location, description, manager_id)
        self.notify(SITES_CHANGED)
        return site

    def update_site(self, site_id, name=None, location=None, description=None):
        site = self.sites.update_site(site_id, name, location, description)
        self.notify(SITES_CHANGED)
        return site

    def assign_site_manager(self, site_id, manager_id):
        site = self.sites.assign_manager(site_id, manager_id)
        self.notify(SITES_CHANGED)
        return site

    def remove_site(self, site_id):
        """Remove a site (BR-06) and its announcements."""
        site = self.sites.remove_site(site_id)
        self.announcements.remove_for_site(site_id)
        self.notify(SITES_CHANGED)
        self.notify(ANNOUNCEMENTS_CHANGED)
        return site

    def get_site(self, site_id):
        return self.sites.get_site(site_id)

    def list_sites(self):
        return self.sites.list_sites()

    # ========================================================== facilities
    def add_facility(self, site_id, name, description=""):
        facility = self.sites.add_facility(site_id, name, description)
        self.notify(SITES_CHANGED)
        return facility

    def update_facility(self, site_id, facility_id, name=None, description=None):
        facility = self.sites.update_facility(site_id, facility_id, name, description)
        self.notify(SITES_CHANGED)
        return facility

    def remove_facility(self, site_id, facility_id):
        facility = self.sites.remove_facility(site_id, facility_id)
        self.notify(SITES_CHANGED)
        return facility

    # =============================================================== plots
    def add_plot(self, site_id, size_m2, location):
        plot = self.sites.add_plot(site_id, size_m2, location)
        self.notify(SITES_CHANGED)
        return plot

    def update_plot(self, plot_id, size_m2=None, location=None):
        plot = self.sites.update_plot(plot_id, size_m2, location)
        self.notify(SITES_CHANGED)
        return plot

    def set_plot_available(self, plot_id, available):
        plot = self.sites.set_plot_available(plot_id, available)
        self.notify(SITES_CHANGED)
        return plot

    def remove_plot(self, plot_id):
        plot = self.sites.remove_plot(plot_id)
        self.notify(SITES_CHANGED)
        return plot

    def get_plot(self, plot_id):
        return self.sites.get_plot(plot_id)

    def list_plots(self, site_id=None, status=None):
        return self.sites.list_plots(site_id, status)

    # ======================================================== plot holders
    def register_plot_holder(self, membership_type, full_name, email, phone, address, concession_reason=""):
        holder = self.holders.register(membership_type, full_name, email, phone, address, concession_reason)
        self.notify(HOLDERS_CHANGED)
        return holder

    def update_plot_holder(self, holder_id, full_name=None, email=None, phone=None, address=None,
                           concession_reason=None):
        holder = self.holders.update(holder_id, full_name, email, phone, address, concession_reason)
        self.notify(HOLDERS_CHANGED)
        return holder

    def remove_plot_holder(self, holder_id):
        """BR-08: a holder with an active plot or money owed cannot be removed."""
        holder = self.holders.get(holder_id)
        if self.allocations.active_for_holder(holder):
            raise BusinessRuleError(f"{holder.full_name} still holds a plot; end the allocation first.")
        owed = self.charges.outstanding_for_holder(holder_id)
        if owed > 0:
            raise BusinessRuleError(f"{holder.full_name} still owes {format_pence(owed)} and cannot be removed.")
        self.holders.remove(holder_id)
        self.notify(HOLDERS_CHANGED)
        return holder

    def get_plot_holder(self, holder_id):
        return self.holders.get(holder_id)

    def list_plot_holders(self, membership_type=None):
        return self.holders.list_holders(membership_type)

    def search_plot_holders(self, text):
        return self.holders.search(text)

    # ========================================================= allocations
    def allocate_plot(self, holder_id, plot_id, start_date=None):
        """Allocate a plot and raise its annual charge (DD-05). Returns (allocation, charge).

        If the charge cannot be created the allocation is undone, so the system is
        never left with an allocation that has no charge.
        """
        allocation = self.allocations.allocate(holder_id, plot_id, start_date)
        try:
            charge = self.charges.create_charge(allocation)
        except Exception:
            self.allocations.delete(allocation.allocation_id)
            raise
        self.notify(ALLOCATIONS_CHANGED)
        self.notify(PAYMENTS_CHANGED)
        return allocation, charge

    def change_allocation_date(self, allocation_id, new_date):
        allocation = self.allocations.change_start_date(allocation_id, new_date)
        self.notify(ALLOCATIONS_CHANGED)
        return allocation

    def transfer_allocation(self, allocation_id, new_plot_id):
        allocation = self.allocations.transfer(allocation_id, new_plot_id)
        self.notify(ALLOCATIONS_CHANGED)
        self.notify(SITES_CHANGED)
        return allocation

    def end_allocation(self, allocation_id, end_date=None):
        allocation = self.allocations.end(allocation_id, end_date)
        self.notify(ALLOCATIONS_CHANGED)
        self.notify(SITES_CHANGED)
        return allocation

    def delete_allocation(self, allocation_id):
        """Remove an allocation made by mistake, with its unpaid charges. Not allowed once paid into."""
        self.allocations.get(allocation_id)
        charges = self.charges.charges_for_allocation(allocation_id)
        if any(charge.payments for charge in charges):
            raise BusinessRuleError(f"Allocation {allocation_id} has payments recorded; end it instead of deleting it.")
        for charge in charges:
            self.charges.remove(charge.charge_id)
        allocation = self.allocations.delete(allocation_id)
        self.notify(ALLOCATIONS_CHANGED)
        self.notify(PAYMENTS_CHANGED)
        self.notify(SITES_CHANGED)
        return allocation

    def get_allocation(self, allocation_id):
        return self.allocations.get(allocation_id)

    def list_allocations(self, active_only=False):
        return self.allocations.list_allocations(active_only)

    # ==================================================== charges/payments
    def get_charge(self, charge_id):
        return self.charges.get(charge_id)

    def list_charges(self, unpaid_only=False):
        return self.charges.list_charges(unpaid_only)

    def set_payment_plan(self, charge_id, instalments):
        charge = self.payments.set_plan(charge_id, instalments)
        self.notify(PAYMENTS_CHANGED)
        return charge

    def record_payment(self, charge_id, method, amount_pence=None, payment_date=None):
        receipt = self.payments.record_payment(charge_id, method, amount_pence, payment_date)
        self.notify(PAYMENTS_CHANGED)
        return receipt

    def get_receipt(self, receipt_number):
        return self.payments.get_receipt(receipt_number)

    def receipt_for_transaction(self, transaction_ref):
        """The receipt issued for a payment, so it can be shown again later (FR-F5)."""
        return self.payments.receipt_for_transaction(transaction_ref)

    # ============================================================= reports
    def system_overview(self):
        return self.reports.system_overview()

    def site_summary(self, site_id):
        return self.reports.site_summary(site_id)

    def occupancy_report(self, site_id=None):
        return self.reports.occupancy(site_id)

    def plot_holder_report(self, holder_id):
        return self.reports.plot_holder_details(holder_id)

    def charges_report(self, site_id=None):
        return self.reports.charges_report(site_id)

    def outstanding_balances(self):
        return self.reports.outstanding_balances()

    def payment_history(self, holder_id=None):
        return self.reports.payment_history(holder_id)

    # ======================================================= announcements
    def publish_announcement(self, site_id, title, description, category="General", publication_date=None):
        announcement = self.announcements.publish(site_id, title, description, category, publication_date)
        self.notify(ANNOUNCEMENTS_CHANGED)
        return announcement

    def update_announcement(self, announcement_id, title=None, description=None, category=None,
                            publication_date=None):
        announcement = self.announcements.update(announcement_id, title, description, category, publication_date)
        self.notify(ANNOUNCEMENTS_CHANGED)
        return announcement

    def get_announcement(self, announcement_id):
        return self.announcements.get(announcement_id)

    def remove_announcement(self, announcement_id):
        announcement = self.announcements.remove(announcement_id)
        self.notify(ANNOUNCEMENTS_CHANGED)
        return announcement

    def list_announcements(self, site_id=None, category=None):
        if site_id:
            return self.announcements.for_site(site_id)
        return self.announcements.list_all(category)

    # ============================================================== export
    CSV_REPORTS = ("occupancy", "outstanding_balances", "payment_history", "charges")

    def export_report_csv(self, report, path):
        """FR-I3: write one report (see ``CSV_REPORTS``) to a CSV file. Returns (full path, number of rows)."""
        builders = {"occupancy": self.reports.occupancy, "outstanding_balances": self.reports.outstanding_balances,
                    "payment_history": self.reports.payment_history, "charges": self.reports.charges_report}
        if report not in builders:
            raise ValidationError(f"Unknown report '{report}'. Choose one of: {', '.join(self.CSV_REPORTS)}.")
        rows = rows_for_csv(builders[report]())
        return self._exporter.export_csv(path, rows), len(rows)
