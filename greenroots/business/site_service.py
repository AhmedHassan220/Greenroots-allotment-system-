"""Sites, plots, facilities and site managers (requirements (a) and (b))."""

from greenroots.common.errors import BusinessRuleError, NotFoundError, ValidationError
from greenroots.common.validators import parse_enum, require_text
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.models.enums import PlotStatus
from greenroots.models.person import SiteManager
from greenroots.models.site import AllotmentSite, Facility, Plot


class SiteService:
    """Business logic for allotment sites and everything they contain.

    Plots are owned by their site (aggregate root, DD-03), so a plot is found
    by searching the sites rather than through a separate plot repository.
    """

    def __init__(self, sites: InMemoryRepository, managers: InMemoryRepository, ids: IdGenerator) -> None:
        self._sites = sites
        self._managers = managers
        self._ids = ids

    # =========================================================== site managers
    def add_manager(self, full_name: str, email: str, phone: str) -> SiteManager:
        manager = SiteManager(self._ids.next_id("M"), full_name, email, phone)
        self._managers.add(manager.person_id, manager)
        return manager

    def get_manager(self, manager_id: str) -> SiteManager:
        return self._managers.get(manager_id)

    def list_managers(self) -> list[SiteManager]:
        return self._managers.get_all()

    def update_manager(self, manager_id: str, full_name=None, email=None, phone=None) -> SiteManager:
        manager = self.get_manager(manager_id)
        manager.update_contact(full_name, email, phone)
        return manager

    def sites_managed_by(self, manager_id: str) -> list[AllotmentSite]:
        return self._sites.find(lambda s: s.manager is not None and s.manager.person_id == manager_id)

    def remove_manager(self, manager_id: str) -> SiteManager:
        self.get_manager(manager_id)
        managed = self.sites_managed_by(manager_id)
        if managed:
            names = ", ".join(site.name for site in managed)
            raise BusinessRuleError(f"Site manager {manager_id} still manages {names}; assign another manager first.")
        return self._managers.remove(manager_id)

    # =================================================================== sites
    def _check_unique_name(self, name: str, ignore_site_id: str | None = None) -> None:
        clean = require_text(name, "Site name")
        if self._sites.find_first(lambda s: s.name.lower() == clean.lower() and s.site_id != ignore_site_id):
            raise ValidationError(f"A site called '{clean}' already exists.")

    def add_site(self, name: str, location: str, description: str = "", manager_id: str | None = None) -> AllotmentSite:
        self._check_unique_name(name)
        manager = self.get_manager(manager_id) if manager_id else None
        site = AllotmentSite(self._ids.next_id("S"), name, location, description)
        site.assign_manager(manager)
        self._sites.add(site.site_id, site)
        return site

    def get_site(self, site_id: str) -> AllotmentSite:
        return self._sites.get(site_id)

    def list_sites(self) -> list[AllotmentSite]:
        return self._sites.get_all()

    def update_site(self, site_id: str, name=None, location=None, description=None) -> AllotmentSite:
        site = self.get_site(site_id)
        if name is not None:
            self._check_unique_name(name, ignore_site_id=site_id)
        site.update_details(name, location, description)
        return site

    def assign_manager(self, site_id: str, manager_id: str | None) -> AllotmentSite:
        site = self.get_site(site_id)
        site.assign_manager(self.get_manager(manager_id) if manager_id else None)
        return site

    def remove_site(self, site_id: str) -> AllotmentSite:
        """Remove a site with its plots and facilities. Not allowed while any plot is occupied (BR-06)."""
        site = self.get_site(site_id)
        if site.has_occupied_plots():
            raise BusinessRuleError(f"{site.name} has occupied plots; end those allocations before removing the site.")
        return self._sites.remove(site_id)

    # =================================================================== plots
    def add_plot(self, site_id: str, size_m2: float, location: str) -> Plot:
        site = self.get_site(site_id)
        clean_location = require_text(location, "Plot location")
        if any(p.location.lower() == clean_location.lower() for p in site.list_plots()):
            raise ValidationError(f"{site.name} already has a plot at '{clean_location}'.")
        return site.add_plot(self._ids.next_id("P"), size_m2, clean_location)

    def find_site_of_plot(self, plot_id: str) -> AllotmentSite:
        site = self._sites.find_first(lambda s: s.has_plot(plot_id))
        if site is None:
            raise NotFoundError(f"Plot {plot_id} was not found.")
        return site

    def get_plot(self, plot_id: str) -> Plot:
        return self.find_site_of_plot(plot_id).get_plot(plot_id)

    def list_plots(self, site_id: str | None = None, status=None) -> list[Plot]:
        sites = [self.get_site(site_id)] if site_id else self.list_sites()
        wanted = parse_enum(PlotStatus, status, "Plot status") if status is not None else None
        return [plot for site in sites for plot in site.list_plots() if wanted is None or plot.status is wanted]

    def update_plot(self, plot_id: str, size_m2=None, location=None) -> Plot:
        plot = self.get_plot(plot_id)
        if location is not None:
            site = self.find_site_of_plot(plot_id)
            clean_location = require_text(location, "Plot location")
            if any(p.location.lower() == clean_location.lower() and p is not plot for p in site.list_plots()):
                raise ValidationError(f"{site.name} already has a plot at '{clean_location}'.")
        plot.update(size_m2, location)
        return plot

    def set_plot_available(self, plot_id: str, available: bool) -> Plot:
        """Bring a plot back into use, or take it out of use (e.g. for maintenance)."""
        plot = self.get_plot(plot_id)
        if available:
            if plot.status is PlotStatus.OCCUPIED:
                raise BusinessRuleError(f"Plot {plot_id} is occupied; end its allocation to free it.")
            plot.mark_available()
        else:
            plot.mark_unavailable()
        return plot

    def remove_plot(self, plot_id: str) -> Plot:
        return self.find_site_of_plot(plot_id).remove_plot(plot_id)

    # ============================================================== facilities
    def add_facility(self, site_id: str, name: str, description: str = "") -> Facility:
        return self.get_site(site_id).add_facility(self._ids.next_id("F"), name, description)

    def update_facility(self, site_id: str, facility_id: str, name=None, description=None) -> Facility:
        facility = self.get_site(site_id).get_facility(facility_id)
        facility.update(name, description)
        return facility

    def remove_facility(self, site_id: str, facility_id: str) -> Facility:
        return self.get_site(site_id).remove_facility(facility_id)
