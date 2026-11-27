"""Sites & Plots screen: allotment sites, their plots and facilities, and site managers
(brief requirements (a) and (b), FR-A1 to FR-A5 and FR-B1 to FR-B4)."""

from tkinter import ttk

from greenroots.business.facade import ALLOCATIONS_CHANGED, HOLDERS_CHANGED, SITES_CHANGED
from greenroots.models.enums import PlotStatus
from greenroots.presentation.base_view import BaseView
from greenroots.presentation.widgets import NONE_CHOICE, PAD, DataTable, Field, choice, id_from_choice, toolbar

ALL = "All"


class SitesView(BaseView):
    key = "sites"
    title = "Sites & Plots"
    events = (SITES_CHANGED, ALLOCATIONS_CHANGED, HOLDERS_CHANGED)

    # ================================================================ build
    def build(self) -> None:
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(1, weight=1)

        sites_box = ttk.LabelFrame(self.frame, text="Allotment sites", padding=PAD)
        sites_box.grid(row=0, column=0, sticky="nsew")
        toolbar(sites_box, [("Add site…", self.add_site), ("Edit site…", self.edit_site),
                            ("Assign manager…", self.assign_manager),
                            ("Remove site", self.remove_site)]).pack(fill="x", pady=(0, PAD))
        self.sites_table = DataTable(sites_box, [
            ("id", "ID", 70), ("name", "Name", 210), ("location", "Location", 220),
            ("manager", "Site manager", 150), ("plots", "Plots", 60, "center"),
            ("occupied", "Occupied", 80, "center"), ("facilities", "Facilities", 80, "center")],
            height=5, on_select=self.refresh_details)
        self.sites_table.pack(fill="both", expand=True)

        self.details = ttk.Notebook(self.frame)
        self.details.grid(row=1, column=0, sticky="nsew", pady=(PAD * 2, 0))
        self._build_plots_tab()
        self._build_facilities_tab()
        self._build_managers_tab()

    def _build_plots_tab(self) -> None:
        tab = ttk.Frame(self.details, padding=PAD)
        self.details.add(tab, text="Plots")
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=(0, PAD))
        toolbar(top, [("Add plot…", self.add_plot), ("Edit plot…", self.edit_plot),
                      ("Mark available", lambda: self.set_plot_available(True)),
                      ("Mark unavailable", lambda: self.set_plot_available(False)),
                      ("Remove plot", self.remove_plot)]).pack(side="left")
        self.status_filter = ttk.Combobox(top, values=[ALL] + [s.value for s in PlotStatus], state="readonly",
                                          width=12)
        self.status_filter.set(ALL)
        self.status_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh_details())
        self.status_filter.pack(side="right")
        ttk.Label(top, text="Status:").pack(side="right", padx=(0, PAD))
        self.plots_caption = ttk.Label(tab, style="Caption.TLabel")
        self.plots_caption.pack(fill="x")
        self.plots_table = DataTable(tab, [
            ("id", "Plot ID", 80), ("location", "Location", 200), ("size", "Size (m²)", 90, "e"),
            ("status", "Status", 110), ("holder", "Plot holder", 180), ("allocation", "Allocation", 90)],
            height=8)
        self.plots_table.pack(fill="both", expand=True)

    def _build_facilities_tab(self) -> None:
        tab = ttk.Frame(self.details, padding=PAD)
        self.details.add(tab, text="Facilities")
        toolbar(tab, [("Add facility…", self.add_facility), ("Edit facility…", self.edit_facility),
                      ("Remove facility", self.remove_facility)]).pack(fill="x", pady=(0, PAD))
        self.facilities_caption = ttk.Label(tab, style="Caption.TLabel")
        self.facilities_caption.pack(fill="x")
        self.facilities_table = DataTable(tab, [("id", "ID", 80), ("name", "Facility", 180),
                                                ("description", "Description", 420)], height=8)
        self.facilities_table.pack(fill="both", expand=True)

    def _build_managers_tab(self) -> None:
        tab = ttk.Frame(self.details, padding=PAD)
        self.details.add(tab, text="Site managers")
        toolbar(tab, [("Add manager…", self.add_manager), ("Edit manager…", self.edit_manager),
                      ("Remove manager", self.remove_manager)]).pack(fill="x", pady=(0, PAD))
        self.managers_table = DataTable(tab, [
            ("id", "ID", 80), ("name", "Name", 180), ("email", "Email", 220), ("phone", "Phone", 120),
            ("sites", "Sites managed", 260)], height=8)
        self.managers_table.pack(fill="both", expand=True)

    # ============================================================== refresh
    def refresh(self) -> None:
        rows = []
        for site in self.facade.list_sites():
            plots = site.list_plots()
            occupied = sum(1 for plot in plots if plot.status is PlotStatus.OCCUPIED)
            rows.append((site.site_id, (site.site_id, site.name, site.location,
                                        site.manager.full_name if site.manager else "Not assigned",
                                        len(plots), occupied, len(site.list_facilities()))))
        self.sites_table.load(rows)
        if not self.sites_table.selected_id() and rows:
            self.sites_table.select(rows[0][0])
        self.refresh_details()
        self._refresh_managers()

    def refresh_details(self) -> None:
        """Show the plots and facilities of the selected site."""
        site_id = self.sites_table.selected_id()
        if not site_id:
            self.plots_caption.configure(text="Add a site to start adding plots.")
            self.facilities_caption.configure(text="")
            self.plots_table.load([])
            self.facilities_table.load([])
            return
        site = self.facade.get_site(site_id)
        status = self.status_filter.get()
        plot_rows = [(row["plot_id"], (row["plot_id"], row["location"], f"{row['size_m2']:g}", row["status"],
                                       row["holder"], row["allocation_id"]))
                     for row in self.facade.occupancy_report(site_id) if status == ALL or row["status"] == status]
        self.plots_caption.configure(text=f"Plots at {site.name}  ({len(plot_rows)} shown)")
        self.plots_table.load(plot_rows)
        self.facilities_caption.configure(text=f"Shared facilities at {site.name}")
        self.facilities_table.load([(f.facility_id, (f.facility_id, f.name, f.description))
                                    for f in site.list_facilities()])

    def _refresh_managers(self) -> None:
        sites = self.facade.list_sites()
        rows = []
        for manager in self.facade.list_site_managers():
            managed = [site.name for site in sites if site.manager is manager]
            rows.append((manager.person_id, (manager.person_id, manager.full_name, manager.email, manager.phone,
                                             ", ".join(managed) or "-")))
        self.managers_table.load(rows)

    def _manager_choices(self) -> list[str]:
        return [NONE_CHOICE] + [choice(m.person_id, m.full_name) for m in self.facade.list_site_managers()]

    # ================================================================ sites
    def add_site(self):
        fields = [Field("name", "Site name"), Field("location", "Location"),
                  Field("description", "Description", "text"),
                  Field("manager", "Site manager", "combo", self._manager_choices(), NONE_CHOICE)]
        return self.open_form("Add allotment site", fields, lambda v: self.facade.add_site(
            v["name"], v["location"], v["description"], id_from_choice(v["manager"]) or None),
            on_success=lambda site: self.sites_table.select(site.site_id), submit_text="Add site")

    def edit_site(self):
        site_id = self.selected(self.sites_table, "a site")
        if not site_id:
            return None
        site = self.facade.get_site(site_id)
        fields = [Field("name", "Site name", initial=site.name), Field("location", "Location", initial=site.location),
                  Field("description", "Description", "text", initial=site.description)]
        return self.open_form(f"Edit site {site_id}", fields, lambda v: self.facade.update_site(
            site_id, v["name"], v["location"], v["description"]))

    def assign_manager(self):
        site_id = self.selected(self.sites_table, "a site")
        if not site_id:
            return None
        site = self.facade.get_site(site_id)
        current = choice(site.manager.person_id, site.manager.full_name) if site.manager else NONE_CHOICE
        fields = [Field("site", "Site", "label", initial=site.name),
                  Field("manager", "Site manager", "combo", self._manager_choices(), current,
                        hint="Choose (none) to remove the current manager.")]
        return self.open_form("Assign site manager", fields, lambda v: self.facade.assign_site_manager(
            site_id, id_from_choice(v["manager"]) or None))

    def remove_site(self):
        site_id = self.selected(self.sites_table, "a site")
        if site_id and self.confirm(f"Remove site {site_id}? Its plots, facilities and announcements "
                                    "are removed too. A site with occupied plots cannot be removed."):
            return self.run_action(self.facade.remove_site, site_id)
        return None

    # ================================================================ plots
    def add_plot(self):
        site_id = self.selected(self.sites_table, "the site for the new plot")
        if not site_id:
            return None
        site = self.facade.get_site(site_id)
        fields = [Field("site", "Site", "label", initial=site.name),
                  Field("size", "Size (m²)", hint="For example 250 for a full plot, 125 for a half plot."),
                  Field("location", "Location on site", hint="For example: Row A, Plot 3")]
        return self.open_form("Add plot", fields, lambda v: self.facade.add_plot(site_id, v["size"], v["location"]),
                              on_success=lambda plot: self.plots_table.select(plot.plot_id), submit_text="Add plot")

    def edit_plot(self):
        plot_id = self.selected(self.plots_table, "a plot")
        if not plot_id:
            return None
        plot = self.facade.get_plot(plot_id)
        fields = [Field("size", "Size (m²)", initial=f"{plot.size_m2:g}"),
                  Field("location", "Location on site", initial=plot.location)]
        return self.open_form(f"Edit plot {plot_id}", fields, lambda v: self.facade.update_plot(
            plot_id, v["size"], v["location"]))

    def set_plot_available(self, available: bool):
        plot_id = self.selected(self.plots_table, "a plot")
        if plot_id:
            return self.run_action(self.facade.set_plot_available, plot_id, available)
        return None

    def remove_plot(self):
        plot_id = self.selected(self.plots_table, "a plot")
        if plot_id and self.confirm(f"Remove plot {plot_id}? An occupied plot cannot be removed."):
            return self.run_action(self.facade.remove_plot, plot_id)
        return None

    # =========================================================== facilities
    def add_facility(self):
        site_id = self.selected(self.sites_table, "a site")
        if not site_id:
            return None
        fields = [Field("site", "Site", "label", initial=self.facade.get_site(site_id).name),
                  Field("name", "Facility name", hint="For example: Water supply, Tool shed, Toilets"),
                  Field("description", "Description", "text")]
        return self.open_form("Add shared facility", fields, lambda v: self.facade.add_facility(
            site_id, v["name"], v["description"]), submit_text="Add facility")

    def edit_facility(self):
        site_id = self.sites_table.selected_id()
        facility_id = self.selected(self.facilities_table, "a facility")
        if not (site_id and facility_id):
            return None
        facility = next(f for f in self.facade.get_site(site_id).list_facilities() if f.facility_id == facility_id)
        fields = [Field("name", "Facility name", initial=facility.name),
                  Field("description", "Description", "text", initial=facility.description)]
        return self.open_form(f"Edit facility {facility_id}", fields, lambda v: self.facade.update_facility(
            site_id, facility_id, v["name"], v["description"]))

    def remove_facility(self):
        site_id = self.sites_table.selected_id()
        facility_id = self.selected(self.facilities_table, "a facility")
        if site_id and facility_id and self.confirm(f"Remove facility {facility_id}?"):
            return self.run_action(self.facade.remove_facility, site_id, facility_id)
        return None

    # ============================================================= managers
    def add_manager(self):
        fields = [Field("name", "Full name"), Field("email", "Email"),
                  Field("phone", "Phone", hint="UK number, for example 07700 900123")]
        return self.open_form("Add site manager", fields, lambda v: self.facade.add_site_manager(
            v["name"], v["email"], v["phone"]), submit_text="Add manager")

    def edit_manager(self):
        manager_id = self.selected(self.managers_table, "a site manager")
        if not manager_id:
            return None
        manager = next(m for m in self.facade.list_site_managers() if m.person_id == manager_id)
        fields = [Field("name", "Full name", initial=manager.full_name),
                  Field("email", "Email", initial=manager.email), Field("phone", "Phone", initial=manager.phone)]
        return self.open_form(f"Edit site manager {manager_id}", fields, lambda v: self.facade.update_site_manager(
            manager_id, v["name"], v["email"], v["phone"]))

    def remove_manager(self):
        manager_id = self.selected(self.managers_table, "a site manager")
        if manager_id and self.confirm(f"Remove site manager {manager_id}?"):
            return self.run_action(self.facade.remove_site_manager, manager_id)
        return None
