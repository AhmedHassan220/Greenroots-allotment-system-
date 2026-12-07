"""Class-level tests: people, plot holders, sites, plots and facilities."""

import unittest

from greenroots.common.errors import BusinessRuleError, PlotUnavailableError, ValidationError
from greenroots.models import (AllotmentSite, ConcessionaryMember, MembershipType, Person, Plot, PlotHolder,
                               PlotStatus, StandardMember)


def standard(n=1):
    return StandardMember(f"H-{n:04d}", f"Holder {n}", f"h{n}@example.com", f"07700 900{n:03d}", "1 Lane")


def concessionary(n=2):
    return ConcessionaryMember(f"H-{n:04d}", f"Holder {n}", f"h{n}@example.com", f"07700 900{n:03d}", "1 Lane",
                               "Senior citizen")


class TestPeople(unittest.TestCase):
    def test_person_and_plot_holder_are_abstract(self):
        """UT-08 Abstract classes cannot be instantiated."""
        with self.assertRaises(TypeError):
            Person("X-1", "Name", "a@example.com", "07700900000")
        with self.assertRaises(TypeError):
            PlotHolder("X-1", "Name", "a@example.com", "07700900000", "Address")

    def test_update_contact_is_all_or_nothing(self):
        """UT-09 A failed update leaves every field unchanged (encapsulation)."""
        holder = standard()
        with self.assertRaises(ValidationError):
            holder.update_contact(full_name="New Name", email="not-an-email")
        self.assertEqual(holder.full_name, "Holder 1")
        holder.update_contact(full_name="New Name", phone="+44 7700 900999")
        self.assertEqual((holder.full_name, holder.phone), ("New Name", "07700900999"))

    def test_membership_rules_are_polymorphic(self):
        """UT-10 Each member type supplies its own limit and discount (LSP)."""
        rules = {type(h): (h.membership_type(), h.max_active_plots(), h.rent_discount_rate())
                 for h in (standard(), concessionary())}
        self.assertEqual(rules[StandardMember], (MembershipType.STANDARD, 2, 0.0))
        self.assertEqual(rules[ConcessionaryMember], (MembershipType.CONCESSIONARY, 1, 0.5))


class TestPlot(unittest.TestCase):
    def setUp(self):
        self.plot = Plot("P-0001", "S-0001", 250, "Row A, Plot 1")

    def test_cannot_occupy_an_occupied_plot(self):
        """UT-11 BR-01: an occupied plot cannot be occupied again."""
        self.plot.mark_occupied()
        with self.assertRaises(PlotUnavailableError):
            self.plot.mark_occupied()


class TestAllotmentSite(unittest.TestCase):
    def setUp(self):
        self.site = AllotmentSite("S-0001", "Riverside", "Riverside Lane")

    def test_occupied_plot_cannot_be_removed(self):
        """UT-12 BR-07: an occupied plot cannot be removed."""
        plot = self.site.add_plot("P-0001", 125, "Row A")
        plot.mark_occupied()
        with self.assertRaises(BusinessRuleError):
            self.site.remove_plot("P-0001")

    def test_occupancy_and_area(self):
        """UT-13 Occupancy counts and total area are calculated from the plots."""
        self.site.add_plot("P-0001", 125, "Row A").mark_occupied()
        self.site.add_plot("P-0002", 250, "Row B").mark_unavailable()
        self.site.add_plot("P-0003", 62.5, "Row C")
        self.assertEqual(self.site.occupancy(),
                         {PlotStatus.AVAILABLE: 1, PlotStatus.OCCUPIED: 1, PlotStatus.UNAVAILABLE: 1})
        self.assertEqual(self.site.total_area_m2(), 437.5)
        self.assertTrue(self.site.has_occupied_plots())


if __name__ == "__main__":
    unittest.main()
