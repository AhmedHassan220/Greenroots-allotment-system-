"""Component tests: SiteService and PlotHolderService working with real in-memory repositories."""

import unittest

from greenroots.business.plot_holder_service import PlotHolderService
from greenroots.business.site_service import SiteService
from greenroots.common.errors import BusinessRuleError, NotFoundError, ValidationError
from greenroots.data_access import IdGenerator, InMemoryRepository
from greenroots.models import ConcessionaryMember, StandardMember
from tests.helpers import holder_details


class TestSiteService(unittest.TestCase):
    def setUp(self):
        self.sites = SiteService(InMemoryRepository("Site"), InMemoryRepository("Site manager"), IdGenerator())
        self.manager = self.sites.add_manager("Ahmad", "ahmad@gmail.com", "07700900012")
        self.site = self.sites.add_site("Riverside", "Riverside Lane", "", self.manager.person_id)

    def test_add_site_generates_id_and_assigns_manager(self):
        """CT-01 New sites get system IDs and their manager (FR-A1, FR-A3)."""
        self.assertEqual(self.site.site_id, "S-0001")
        self.assertIs(self.site.manager, self.manager)

    def test_plots_have_unique_system_ids_and_locations(self):
        """CT-02 FR-B1: plot IDs are unique across all sites; a location is used once per site."""
        other = self.sites.add_site("Oakfield", "Oakfield Road")
        p1 = self.sites.add_plot(self.site.site_id, 250, "Row A")
        p2 = self.sites.add_plot(other.site_id, 250, "Row A")  # same location, different site: allowed
        self.assertNotEqual(p1.plot_id, p2.plot_id)
        with self.assertRaises(ValidationError):
            self.sites.add_plot(self.site.site_id, 125, "row a")
        self.assertIs(self.sites.get_plot(p2.plot_id), p2)
        self.assertIs(self.sites.find_site_of_plot(p2.plot_id), other)

    def test_site_with_occupied_plots_cannot_be_removed(self):
        """CT-03 BR-06: removing a site with occupied plots is blocked."""
        plot = self.sites.add_plot(self.site.site_id, 250, "Row A")
        plot.mark_occupied()
        with self.assertRaises(BusinessRuleError):
            self.sites.remove_site(self.site.site_id)
        plot.mark_available()
        self.sites.remove_site(self.site.site_id)
        with self.assertRaises(NotFoundError):
            self.sites.get_plot(plot.plot_id)

    def test_facilities_through_the_service(self):
        """CT-04 FR-A4: facilities are added, updated and removed."""
        facility = self.sites.add_facility(self.site.site_id, "Water supply", "Standpipes")
        self.sites.update_facility(self.site.site_id, facility.facility_id, description="Two standpipes")
        self.assertEqual(facility.description, "Two standpipes")
        self.sites.remove_facility(self.site.site_id, facility.facility_id)
        self.assertEqual(self.site.list_facilities(), [])


class TestPlotHolderService(unittest.TestCase):
    def setUp(self):
        self.service = PlotHolderService(InMemoryRepository("Plot holder"), IdGenerator())

    def test_register_creates_correct_subclass(self):
        """CT-05 FR-C1/C2: registration uses the factory and generates IDs."""
        a = self.service.register("standard", **holder_details(1))
        b = self.service.register("concessionary", **holder_details(2), concession_reason="Student")
        self.assertIsInstance(a, StandardMember)
        self.assertIsInstance(b, ConcessionaryMember)
        self.assertEqual((a.person_id, b.person_id), ("H-0001", "H-0002"))

    def test_email_must_be_unique(self):
        """CT-06 Two holders cannot share an email address."""
        self.service.register("standard", **holder_details(1))
        duplicate = holder_details(2) | {"email": "HOLDER1@example.com"}
        with self.assertRaises(ValidationError):
            self.service.register("standard", **duplicate)
        second = self.service.register("standard", **holder_details(2))
        with self.assertRaises(ValidationError):
            self.service.update(second.person_id, email="holder1@example.com")


if __name__ == "__main__":
    unittest.main()
