"""Allocation of a plot to a plot holder (FR-D1 to FR-D5)."""

from datetime import date

from greenroots.common.errors import BusinessRuleError, ValidationError
from greenroots.common.validators import require_date, require_text
from greenroots.models.enums import AllocationStatus
from greenroots.models.plot_holder import PlotHolder
from greenroots.models.site import Plot


class Allocation:
    """Links one plot holder to one plot from a start date.

    The allocation refers to (but does not own) the holder and the plot, which
    exist before and after it (association). Ending an allocation keeps the
    record as history instead of deleting it (DD-04). Plot status changes are
    coordinated by ``AllocationService`` so the rules live in one place.
    """

    def __init__(self, allocation_id: str, plot_holder: PlotHolder, plot: Plot, start_date: date) -> None:
        if not isinstance(plot_holder, PlotHolder):
            raise ValidationError("An allocation needs a registered plot holder.")
        if not isinstance(plot, Plot):
            raise ValidationError("An allocation needs a plot.")
        self._allocation_id = require_text(allocation_id, "Allocation ID", 20)
        self._plot_holder = plot_holder
        self._plot = plot
        self._start_date = require_date(start_date, "Allocation date")
        self._end_date: date | None = None
        self._status = AllocationStatus.ACTIVE

    @property
    def allocation_id(self) -> str:
        return self._allocation_id

    @property
    def plot_holder(self) -> PlotHolder:
        return self._plot_holder

    @property
    def plot(self) -> Plot:
        return self._plot

    @property
    def start_date(self) -> date:
        return self._start_date

    @property
    def end_date(self) -> date | None:
        return self._end_date

    @property
    def status(self) -> AllocationStatus:
        return self._status

    def is_active(self) -> bool:
        return self._status is AllocationStatus.ACTIVE

    def _require_active(self, action: str) -> None:
        if not self.is_active():
            raise BusinessRuleError(f"Allocation {self._allocation_id} has ended and cannot be {action}.")

    def change_start_date(self, new_date: date) -> None:
        self._require_active("changed")
        self._start_date = require_date(new_date, "Allocation date")

    def transfer_to(self, new_plot: Plot) -> None:
        """Point the allocation at a different plot (the service updates both plots' status)."""
        self._require_active("transferred")
        if not isinstance(new_plot, Plot):
            raise ValidationError("A transfer needs a plot.")
        if new_plot is self._plot:
            raise BusinessRuleError(f"Allocation {self._allocation_id} is already for plot {new_plot.plot_id}.")
        self._plot = new_plot

    def end(self, end_date: date) -> None:
        self._require_active("ended again")
        end = require_date(end_date, "End date")
        if end < self._start_date:
            raise ValidationError("End date cannot be before the allocation date.")
        self._end_date = end
        self._status = AllocationStatus.ENDED

    def __str__(self) -> str:
        return f"{self._allocation_id}: {self._plot_holder.full_name} -> {self._plot.plot_id} ({self._status.value})"
