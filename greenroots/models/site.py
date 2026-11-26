"""Allotment sites and the plots and facilities they contain (composition)."""

from greenroots.common.errors import BusinessRuleError, NotFoundError, PlotUnavailableError, ValidationError
from greenroots.common.validators import optional_text, require_positive_number, require_text
from greenroots.models.enums import PlotStatus
from greenroots.models.person import SiteManager

MAX_PLOT_SIZE_M2 = 5000


class Plot:
    """A single allotment plot. It is the Information Expert for its own status."""

    def __init__(self, plot_id: str, site_id: str, size_m2: float, location: str) -> None:
        self._plot_id = require_text(plot_id, "Plot ID", 20)
        self._site_id = require_text(site_id, "Site ID", 20)
        self._size_m2 = require_positive_number(size_m2, "Plot size (m²)", MAX_PLOT_SIZE_M2)
        self._location = require_text(location, "Plot location")
        self._status = PlotStatus.AVAILABLE

    @property
    def plot_id(self) -> str:
        return self._plot_id

    @property
    def site_id(self) -> str:
        return self._site_id

    @property
    def size_m2(self) -> float:
        return self._size_m2

    @property
    def location(self) -> str:
        return self._location

    @property
    def status(self) -> PlotStatus:
        return self._status

    def is_available(self) -> bool:
        return self._status is PlotStatus.AVAILABLE

    def mark_occupied(self) -> None:
        """Called when the plot is allocated. Only an available plot can be occupied (BR-01)."""
        if not self.is_available():
            raise PlotUnavailableError(f"Plot {self._plot_id} is {self._status.value.lower()} and cannot be allocated.")
        self._status = PlotStatus.OCCUPIED

    def mark_available(self) -> None:
        self._status = PlotStatus.AVAILABLE

    def mark_unavailable(self) -> None:
        """Take a plot out of use (e.g. for maintenance). An occupied plot must be released first."""
        if self._status is PlotStatus.OCCUPIED:
            raise BusinessRuleError(f"Plot {self._plot_id} is occupied; "
                                    "end its allocation before marking it unavailable.")
        self._status = PlotStatus.UNAVAILABLE

    def update(self, size_m2: float | None = None, location: str | None = None) -> None:
        new_size = (require_positive_number(size_m2, "Plot size (m²)", MAX_PLOT_SIZE_M2)
                    if size_m2 is not None else self._size_m2)
        new_location = require_text(location, "Plot location") if location is not None else self._location
        self._size_m2, self._location = new_size, new_location

    def __str__(self) -> str:
        return f"{self._plot_id} ({self._location}, {self._size_m2:g} m², {self._status.value})"


class Facility:
    """A shared facility at a site, such as a water supply or tool shed."""

    def __init__(self, facility_id: str, name: str, description: str = "") -> None:
        self._facility_id = require_text(facility_id, "Facility ID", 20)
        self._name = require_text(name, "Facility name")
        self._description = optional_text(description, "Facility description", multiline=True)

    @property
    def facility_id(self) -> str:
        return self._facility_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    def update(self, name: str | None = None, description: str | None = None) -> None:
        new_name = require_text(name, "Facility name") if name is not None else self._name
        new_description = (optional_text(description, "Facility description", multiline=True)
                           if description is not None else self._description)
        self._name, self._description = new_name, new_description

    def __str__(self) -> str:
        return self._name


class AllotmentSite:
    """An allotment site. It owns (composes) its plots and facilities and is the
    GRASP Creator for them: plots are only created through ``add_plot``."""

    def __init__(self, site_id: str, name: str, location: str, description: str = "") -> None:
        self._site_id = require_text(site_id, "Site ID", 20)
        self._name = require_text(name, "Site name")
        self._location = require_text(location, "Site location", 200)
        self._description = optional_text(description, "Site description", multiline=True)
        self._manager: SiteManager | None = None
        self._plots: dict[str, Plot] = {}
        self._facilities: dict[str, Facility] = {}

    # ----------------------------------------------------------------- details
    @property
    def site_id(self) -> str:
        return self._site_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def location(self) -> str:
        return self._location

    @property
    def description(self) -> str:
        return self._description

    @property
    def manager(self) -> SiteManager | None:
        return self._manager

    def update_details(self, name: str | None = None, location: str | None = None,
                       description: str | None = None) -> None:
        new_name = require_text(name, "Site name") if name is not None else self._name
        new_location = (require_text(location, "Site location", 200)
                        if location is not None else self._location)
        new_description = (optional_text(description, "Site description", multiline=True)
                           if description is not None else self._description)
        self._name, self._location, self._description = new_name, new_location, new_description

    def assign_manager(self, manager: SiteManager | None) -> None:
        """Assign a site manager, or pass None to leave the site without one."""
        if manager is not None and not isinstance(manager, SiteManager):
            raise ValidationError("Only a site manager can be assigned to a site.")
        self._manager = manager

    # ------------------------------------------------------------------- plots
    def add_plot(self, plot_id: str, size_m2: float, location: str) -> Plot:
        if plot_id in self._plots:
            raise ValidationError(f"Plot {plot_id} already exists at {self._name}.")
        plot = Plot(plot_id, self._site_id, size_m2, location)
        self._plots[plot.plot_id] = plot
        return plot

    def has_plot(self, plot_id: str) -> bool:
        return plot_id in self._plots

    def get_plot(self, plot_id: str) -> Plot:
        try:
            return self._plots[plot_id]
        except KeyError:
            raise NotFoundError(f"Plot {plot_id} was not found at {self._name}.") from None

    def remove_plot(self, plot_id: str) -> Plot:
        """Remove a plot. An occupied plot cannot be removed (BR-07)."""
        plot = self.get_plot(plot_id)
        if plot.status is PlotStatus.OCCUPIED:
            raise BusinessRuleError(f"Plot {plot_id} is occupied; end its allocation before removing it.")
        return self._plots.pop(plot_id)

    def list_plots(self) -> list[Plot]:
        """Return a copy of the plots, so callers cannot change the site's collection."""
        return list(self._plots.values())

    def occupancy(self) -> dict[PlotStatus, int]:
        counts = {status: 0 for status in PlotStatus}
        for plot in self._plots.values():
            counts[plot.status] += 1
        return counts

    def has_occupied_plots(self) -> bool:
        return any(plot.status is PlotStatus.OCCUPIED for plot in self._plots.values())

    def total_area_m2(self) -> float:
        return sum(plot.size_m2 for plot in self._plots.values())

    # -------------------------------------------------------------- facilities
    def add_facility(self, facility_id: str, name: str, description: str = "") -> Facility:
        if facility_id in self._facilities:
            raise ValidationError(f"Facility {facility_id} already exists at {self._name}.")
        clean_name = require_text(name, "Facility name")
        if any(f.name.lower() == clean_name.lower() for f in self._facilities.values()):
            raise ValidationError(f"{self._name} already has a facility called '{clean_name}'.")
        facility = Facility(facility_id, clean_name, description)
        self._facilities[facility.facility_id] = facility
        return facility

    def get_facility(self, facility_id: str) -> Facility:
        try:
            return self._facilities[facility_id]
        except KeyError:
            raise NotFoundError(f"Facility {facility_id} was not found at {self._name}.") from None

    def remove_facility(self, facility_id: str) -> Facility:
        self.get_facility(facility_id)
        return self._facilities.pop(facility_id)

    def list_facilities(self) -> list[Facility]:
        return list(self._facilities.values())

    def __str__(self) -> str:
        return f"{self._name} ({self._site_id})"
