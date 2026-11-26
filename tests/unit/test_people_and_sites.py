"""Class-level tests: people, plot holders, sites, plots and facilities."""

import unittest

from greenroots.common.errors import BusinessRuleError, NotFoundError, PlotUnavailableError, ValidationError
from greenroots.models import (AllotmentSite, ConcessionaryMember, MembershipType, Person, Plot, PlotHolder,
                               PlotStatus, SiteManager, StandardMember)


def standard(n=1):
    return StandardMember(f"H-{n:04d}", f"Holder {n}", f"h{n}@example.com", f"07700 900{n:03d}", "1 Lane")


def concessionary(n=2):
    return ConcessionaryMember(f"H-{n:04d}", f"Holder {n}", f"h{n}@example.com", f"07700 900{n:03d}", "1 Lane",
                               "Senior citizen")


class TestPeople(unittest.TestCase):
    def test_person_and_plot_holder_are_abstract(self):
        """UT-18 Abstract classes cannot be instantiated."""
        with self.assertRaises(TypeError):
            Person("X-1", "Name", "a@example.com", "07700900000")
        with self.assertRaises(TypeError):
            PlotHolder("X-1", "Name", "a@example.com", "07700900000", "Address")

    def test_site_manager_role(self):
        """UT-19 A site manager is a Person with the Site Manager role."""
        manager = SiteManager("M-0001", "Helen Carter", "helen@example.com", "07700 900101")
        self.assertIsInstance(manager, Person)
        self.assertEqual(manager.role(), "Site Manager")
        self.assertEqual(str(manager), "Helen Carter (M-0001)")

    def test_update_contact_is_all_or_nothing(self):
        """UT-20 A failed update leaves every field unchanged (encapsulation)."""
        holder = standard()
        with self.assertRaises(ValidationError):
            holder.update_contact(full_name="New Name", email="not-an-email")
        self.assertEqual(holder.full_name, "Holder 1")
        holder.update_contact(full_name="New Name", phone="+44 7700 900999")
        self.assertEqual((holder.full_name, holder.phone), ("New Name", "07700900999"))

    def test_properties_are_read_only(self):
        """UT-21 Attributes cannot be assigned directly."""
        holder = standard()
        with self.assertRaises(AttributeError):
            holder.email = "x@example.com"

    def test_membership_rules_are_polymorphic(self):
        """UT-22 Each member type supplies its own limit and discount (LSP)."""
        rules = {type(h): (h.membership_type(), h.max_active_plots(), h.rent_discount_rate())
                 for h in (standard(), concessionary())}
        self.assertEqual(rules[StandardMember], (MembershipType.STANDARD, 2, 0.0))
        self.assertEqual(rules[ConcessionaryMember], (MembershipType.CONCESSIONARY, 1, 0.5))

    def test_concessionary_member_needs_a_reason(self):
        """UT-23 A concessionary member must have a concession reason."""
        with self.assertRaises(ValidationError):
            ConcessionaryMember("H-0009", "Name", "n@example.com", "07700900009", "Lane", "  ")


class TestPlot(unittest.TestCase):
    def setUp(self):
        self.plot = Plot("P-0001", "S-0001", 250, "Row A, Plot 1")

    def test_new_plot_is_available(self):
        """UT-24 A new plot starts as Available."""
        self.assertTrue(self.plot.is_available())
        self.assertIs(self.plot.status, PlotStatus.AVAILABLE)

    def test_cannot_occupy_an_occupied_plot(self):
        """UT-25 BR-01: an occupied plot cannot be occupied again."""
        self.plot.mark_occupied()
        with self.assertRaises(PlotUnavailableError):
            self.plot.mark_occupied()

    def test_occupied_plot_cannot_be_made_unavailable(self):
        """UT-26 An occupied plot cannot be taken out of use."""
        self.plot.mark_occupied()
        with self.assertRaises(BusinessRuleError):
            self.plot.mark_unavailable()

    def test_invalid_sizes_are_rejected(self):
        """UT-27 Plot size must be a positive number up to 5000 m²."""
        for bad in (0, -10, "big", 5001):
            with self.subTest(size=bad), self.assertRaises(ValidationError):
                Plot("P-0002", "S-0001", bad, "Row B")

    def test_update_validates_before_changing(self):
        """UT-28 A failed update leaves the plot unchanged."""
        with self.assertRaises(ValidationError):
            self.plot.update(size_m2=100, location="")
        self.assertEqual(self.plot.size_m2, 250)


class TestAllotmentSite(unittest.TestCase):
    def setUp(self):
        self.site = AllotmentSite("S-0001", "Riverside", "Riverside Lane")

    def test_site_creates_and_owns_plots(self):
        """UT-29 The site creates its plots (Creator) and they record the site ID."""
        plot = self.site.add_plot("P-0001", 125, "Row A")
        self.assertEqual(plot.site_id, "S-0001")
        self.assertIs(self.site.get_plot("P-0001"), plot)

    def test_duplicate_and_missing_plots(self):
        """UT-30 Duplicate plot IDs are rejected and missing plots raise NotFoundError."""
        self.site.add_plot("P-0001", 125, "Row A")
        with self.assertRaises(ValidationError):
            self.site.add_plot("P-0001", 125, "Row B")
        with self.assertRaises(NotFoundError):
            self.site.get_plot("P-9999")

    def test_list_plots_returns_a_copy(self):
        """UT-31 Changing the returned list does not change the site (encapsulation)."""
        self.site.add_plot("P-0001", 125, "Row A")
        self.site.list_plots().clear()
        self.assertEqual(len(self.site.list_plots()), 1)

    def test_occupied_plot_cannot_be_removed(self):
        """UT-32 BR-07: an occupied plot cannot be removed."""
        plot = self.site.add_plot("P-0001", 125, "Row A")
        plot.mark_occupied()
        with self.assertRaises(BusinessRuleError):
            self.site.remove_plot("P-0001")

    def test_occupancy_and_area(self):
        """UT-33 Occupancy counts and total area are calculated from the plots."""
        self.site.add_plot("P-0001", 125, "Row A").mark_occupied()
        self.site.add_plot("P-0002", 250, "Row B").mark_unavailable()
        self.site.add_plot("P-0003", 62.5, "Row C")
        self.assertEqual(self.site.occupancy(),
                         {PlotStatus.AVAILABLE: 1, PlotStatus.OCCUPIED: 1, PlotStatus.UNAVAILABLE: 1})
        self.assertEqual(self.site.total_area_m2(), 437.5)
        self.assertTrue(self.site.has_occupied_plots())

    def test_facilities(self):
        """UT-34 Facilities are added, found and removed; duplicate names are rejected."""
        facility = self.site.add_facility("F-0001", "Water supply", "Standpipes")
        with self.assertRaises(ValidationError):
            self.site.add_facility("F-0002", "water SUPPLY")
        self.assertEqual(self.site.list_facilities(), [facility])
        self.site.remove_facility("F-0001")
        with self.assertRaises(NotFoundError):
            self.site.get_facility("F-0001")

    def test_only_site_managers_can_be_assigned(self):
        """UT-35 assign_manager accepts a SiteManager or None only."""
        with self.assertRaises(ValidationError):
            self.site.assign_manager(standard())
        manager = SiteManager("M-0001", "Helen Carter", "helen@example.com", "07700 900101")
        self.site.assign_manager(manager)
        self.assertIs(self.site.manager, manager)
        self.site.assign_manager(None)
        self.assertIsNone(self.site.manager)


if __name__ == "__main__":
    unittest.main()
