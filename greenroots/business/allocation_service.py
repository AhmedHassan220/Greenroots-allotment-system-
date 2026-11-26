"""Plot allocation (requirement (d)) and its business rules BR-01 to BR-05.

See docs/diagrams/sequence_allocate_plot.png for the message flow of ``allocate``.
"""

from datetime import date, timedelta

from greenroots.common.errors import AllocationLimitError, BusinessRuleError, PlotUnavailableError, ValidationError
from greenroots.common.validators import require_date
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.business.site_service import SiteService
from greenroots.models.allocation import Allocation
from greenroots.models.plot_holder import PlotHolder


class AllocationService:
    """Allocates plots to plot holders and keeps plot status consistent."""

    MAX_DAYS_IN_FUTURE = 30  # BR-05

    def __init__(self, allocations: InMemoryRepository, holders: InMemoryRepository, sites: SiteService,
                 ids: IdGenerator, today_provider=date.today) -> None:
        self._allocations = allocations
        self._holders = holders
        self._sites = sites
        self._ids = ids
        self._today = today_provider  # injected so tests can fix "today" (DIP)

    def _check_date(self, value, field: str) -> date:
        when = require_date(value, field)
        latest = self._today() + timedelta(days=self.MAX_DAYS_IN_FUTURE)
        if when > latest:
            raise ValidationError(f"{field} cannot be more than {self.MAX_DAYS_IN_FUTURE} days in the future.")
        return when

    # ---------------------------------------------------------------- queries
    def get(self, allocation_id: str) -> Allocation:
        return self._allocations.get(allocation_id)

    def list_allocations(self, active_only: bool = False) -> list[Allocation]:
        if active_only:
            return self._allocations.find(lambda a: a.is_active())
        return self._allocations.get_all()

    def active_for_holder(self, holder: PlotHolder) -> list[Allocation]:
        return self._allocations.find(lambda a: a.is_active() and a.plot_holder is holder)

    def history_for_holder(self, holder_id: str) -> list[Allocation]:
        return self._allocations.find(lambda a: a.plot_holder.person_id == holder_id)

    def active_for_plot(self, plot_id: str) -> Allocation | None:
        return self._allocations.find_first(lambda a: a.is_active() and a.plot.plot_id == plot_id)

    # -------------------------------------------------------------- commands
    def allocate(self, holder_id: str, plot_id: str, start_date=None) -> Allocation:
        """Allocate a plot. Nothing changes unless every rule passes."""
        holder = self._holders.get(holder_id)                               # BR-03 registered holder
        plot = self._sites.get_plot(plot_id)
        start = self._check_date(start_date if start_date is not None else self._today(), "Allocation date")  # BR-05
        if not plot.is_available():                                         # BR-01 / BR-02
            raise PlotUnavailableError(f"Plot {plot.plot_id} is {plot.status.value.lower()} and cannot be allocated.")
        active = self.active_for_holder(holder)
        if len(active) >= holder.max_active_plots():                        # BR-04 (polymorphic limit)
            raise AllocationLimitError(
                f"{holder.full_name} is a {holder.membership_label().lower()} member and already holds "
                f"{len(active)} plot(s); the limit is {holder.max_active_plots()}.")
        allocation = Allocation(self._ids.next_id("AL"), holder, plot, start)
        plot.mark_occupied()
        self._allocations.add(allocation.allocation_id, allocation)
        return allocation

    def change_start_date(self, allocation_id: str, new_date) -> Allocation:
        allocation = self.get(allocation_id)
        allocation.change_start_date(self._check_date(new_date, "Allocation date"))
        return allocation

    def transfer(self, allocation_id: str, new_plot_id: str) -> Allocation:
        """Move an active allocation to another available plot (e.g. the holder swaps plots)."""
        allocation = self.get(allocation_id)
        if not allocation.is_active():
            raise BusinessRuleError(f"Allocation {allocation_id} has ended and cannot be transferred.")
        new_plot = self._sites.get_plot(new_plot_id)
        if new_plot is allocation.plot:
            raise BusinessRuleError(f"Allocation {allocation_id} is already for plot {new_plot_id}.")
        new_plot.mark_occupied()           # raises PlotUnavailableError before anything else changes
        old_plot = allocation.plot
        allocation.transfer_to(new_plot)
        old_plot.mark_available()
        return allocation

    def end(self, allocation_id: str, end_date=None) -> Allocation:
        """End an allocation; the record is kept and the plot becomes available (DD-04)."""
        allocation = self.get(allocation_id)
        end = require_date(end_date, "End date") if end_date is not None else self._today()
        if end > self._today():  # fix for defect DEF-03: a future end must not free the plot now
            raise ValidationError("End date cannot be in the future.")
        allocation.end(end)
        allocation.plot.mark_available()
        return allocation

    def delete(self, allocation_id: str) -> Allocation:
        """Remove an allocation entered by mistake. The facade checks it has no payments first."""
        allocation = self.get(allocation_id)
        if allocation.is_active():
            allocation.plot.mark_available()
        return self._allocations.remove(allocation_id)
