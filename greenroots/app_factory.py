"""Composition root: the only place where concrete classes are wired together.

Each object receives its dependencies through its constructor (Dependency
Inversion Principle). ``main.py`` and the tests both call ``build_application``.
"""

from datetime import date

from greenroots.business.allocation_service import AllocationService
from greenroots.business.announcement_service import AnnouncementService
from greenroots.business.charge_service import ChargeService
from greenroots.business.charging import ChargeCalculator
from greenroots.business.facade import GreenRootsFacade
from greenroots.business.payment_service import PaymentProcessor, PaymentService
from greenroots.business.plot_holder_service import PlotHolderService
from greenroots.business.report_service import ReportService
from greenroots.business.site_service import SiteService
from greenroots.data_access.exporter import DataExporter
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository


def build_application(calculator: ChargeCalculator | None = None, processor: PaymentProcessor | None = None,
                      today_provider=date.today) -> GreenRootsFacade:
    """Create repositories -> services -> facade and return the facade."""
    ids = IdGenerator()
    sites_repo = InMemoryRepository("Site")
    managers_repo = InMemoryRepository("Site manager")
    holders_repo = InMemoryRepository("Plot holder")
    allocations_repo = InMemoryRepository("Allocation")
    charges_repo = InMemoryRepository("Charge")
    receipts_repo = InMemoryRepository("Receipt")
    announcements_repo = InMemoryRepository("Announcement")

    sites = SiteService(sites_repo, managers_repo, ids)
    holders = PlotHolderService(holders_repo, ids)
    allocations = AllocationService(allocations_repo, holders_repo, sites, ids, today_provider)
    charges = ChargeService(charges_repo, calculator or ChargeCalculator(), ids)
    payments = PaymentService(charges, receipts_repo, ids, processor, today_provider)
    announcements = AnnouncementService(announcements_repo, sites, ids, today_provider)
    reports = ReportService(sites, holders, allocations, charges, payments, announcements)
    return GreenRootsFacade(sites, holders, allocations, charges, payments, reports, announcements,
                            today_provider, DataExporter())
