"""Component tests: AllocationService business rules BR-01 to BR-05 with real repositories."""

import unittest
from datetime import timedelta

from greenroots.business.allocation_service import AllocationService
from greenroots.business.plot_holder_service import PlotHolderService
from greenroots.business.site_service import SiteService
from greenroots.common.errors import (AllocationLimitError, BusinessRuleError, NotFoundError,
                                      PlotUnavailableError, ValidationError)
from greenroots.data_access import IdGenerator, InMemoryRepository
from greenroots.models import AllocationStatus, PlotStatus
from tests.helpers import FIXED_TODAY, fixed_today, holder_details


class TestAllocationService(unittest.TestCase):
    def setUp(self):
        ids = IdGenerator()
        holders_repo = InMemoryRepository("Plot holder")
        self.allocations_repo = InMemoryRepository("Allocation")
        self.sites = SiteService(InMemoryRepository("Site"), InMemoryRepository("Site manager"), ids)
        self.holders = PlotHolderService(holders_repo, ids)
        self.service = AllocationService(self.allocations_repo, holders_repo, self.sites, ids, fixed_today)
        site = self.sites.add_site("Riverside", "Riverside Lane")
        self.plots = [self.sites.add_plot(site.site_id, 125, f"Row {c}") for c in "ABCD"]
        self.standard = self.holders.register("standard", **holder_details(1))
        self.concession = self.holders.register("concessionary", **holder_details(2), concession_reason="Senior")

    def test_allocate_marks_plot_occupied_and_stores_record(self):
        """CT-14 FR-D1/D2: a valid allocation is stored with today's date and occupies the plot."""
        allocation = self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        self.assertEqual(allocation.start_date, FIXED_TODAY)
        self.assertIs(self.plots[0].status, PlotStatus.OCCUPIED)
        self.assertIs(self.service.get(allocation.allocation_id), allocation)
        self.assertIs(self.service.active_for_plot(self.plots[0].plot_id), allocation)

    def test_occupied_plot_is_rejected_and_nothing_changes(self):
        """CT-15 BR-01/BR-02 (US-06): an occupied plot cannot be allocated to someone else."""
        self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        with self.assertRaises(PlotUnavailableError):
            self.service.allocate(self.concession.person_id, self.plots[0].plot_id)
        self.assertEqual(len(self.allocations_repo), 1)
        self.assertEqual(self.service.active_for_holder(self.concession), [])

    def test_unavailable_plot_is_rejected(self):
        """CT-16 BR-01: a plot under maintenance cannot be allocated."""
        self.sites.set_plot_available(self.plots[1].plot_id, False)
        with self.assertRaises(PlotUnavailableError):
            self.service.allocate(self.standard.person_id, self.plots[1].plot_id)

    def test_standard_member_limit_is_two(self):
        """CT-17 BR-04: a standard member may hold 2 plots, not 3."""
        self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        self.service.allocate(self.standard.person_id, self.plots[1].plot_id)
        with self.assertRaises(AllocationLimitError):
            self.service.allocate(self.standard.person_id, self.plots[2].plot_id)
        self.assertTrue(self.plots[2].is_available())

    def test_concessionary_member_limit_is_one(self):
        """CT-18 BR-04: a concessionary member may hold 1 plot."""
        self.service.allocate(self.concession.person_id, self.plots[0].plot_id)
        with self.assertRaises(AllocationLimitError):
            self.service.allocate(self.concession.person_id, self.plots[1].plot_id)

    def test_ended_allocations_do_not_count_towards_the_limit(self):
        """CT-19 After ending an allocation the holder can take another plot."""
        first = self.service.allocate(self.concession.person_id, self.plots[0].plot_id)
        self.service.end(first.allocation_id)
        self.service.allocate(self.concession.person_id, self.plots[1].plot_id)
        self.assertEqual(len(self.service.history_for_holder(self.concession.person_id)), 2)

    def test_start_date_limit(self):
        """CT-20 BR-05: start date may be up to 30 days ahead, not 31."""
        ok = self.service.allocate(self.standard.person_id, self.plots[0].plot_id, FIXED_TODAY + timedelta(days=30))
        self.assertEqual(ok.start_date, FIXED_TODAY + timedelta(days=30))
        with self.assertRaises(ValidationError):
            self.service.allocate(self.standard.person_id, self.plots[1].plot_id, FIXED_TODAY + timedelta(days=31))
        with self.assertRaises(ValidationError):
            self.service.allocate(self.standard.person_id, self.plots[1].plot_id, "31/12/2026")
        self.assertTrue(self.plots[1].is_available())

    def test_unknown_holder_or_plot(self):
        """CT-21 BR-03: only registered holders and existing plots can be allocated."""
        with self.assertRaises(NotFoundError):
            self.service.allocate("H-9999", self.plots[0].plot_id)
        with self.assertRaises(NotFoundError):
            self.service.allocate(self.standard.person_id, "P-9999")

    def test_end_frees_plot_and_keeps_history(self):
        """CT-22 FR-D4/DD-04: ending frees the plot; the record stays as ENDED."""
        allocation = self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        self.service.end(allocation.allocation_id, FIXED_TODAY)
        self.assertTrue(self.plots[0].is_available())
        self.assertIs(allocation.status, AllocationStatus.ENDED)
        self.assertEqual(self.service.list_allocations(active_only=True), [])
        self.assertEqual(len(self.service.list_allocations()), 1)

    def test_end_date_cannot_be_in_the_future(self):
        """CT-47 DEF-03 regression: a future end date is rejected and the plot stays occupied."""
        allocation = self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        with self.assertRaises(ValidationError):
            self.service.end(allocation.allocation_id, FIXED_TODAY + timedelta(days=7))
        self.assertTrue(allocation.is_active())
        self.assertIs(self.plots[0].status, PlotStatus.OCCUPIED)

    def test_transfer_moves_to_available_plot_only(self):
        """CT-23 FR-D3: transfer frees the old plot and occupies the new one; an occupied target is rejected."""
        a = self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        b = self.service.allocate(self.concession.person_id, self.plots[1].plot_id)
        with self.assertRaises(PlotUnavailableError):
            self.service.transfer(a.allocation_id, self.plots[1].plot_id)
        self.assertIs(a.plot, self.plots[0])                     # unchanged after failure
        self.service.transfer(a.allocation_id, self.plots[2].plot_id)
        self.assertTrue(self.plots[0].is_available())
        self.assertIs(self.plots[2].status, PlotStatus.OCCUPIED)
        with self.assertRaises(BusinessRuleError):
            self.service.transfer(b.allocation_id, self.plots[1].plot_id)

    def test_change_start_date(self):
        """CT-24 FR-D3: the allocation date can be corrected within BR-05."""
        a = self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        self.service.change_start_date(a.allocation_id, "2026-11-01")
        self.assertEqual(a.start_date.isoformat(), "2026-11-01")
        with self.assertRaises(ValidationError):
            self.service.change_start_date(a.allocation_id, FIXED_TODAY + timedelta(days=45))

    def test_delete_frees_plot(self):
        """CT-25 Deleting a mistaken allocation removes it and frees the plot."""
        a = self.service.allocate(self.standard.person_id, self.plots[0].plot_id)
        self.service.delete(a.allocation_id)
        self.assertTrue(self.plots[0].is_available())
        with self.assertRaises(NotFoundError):
            self.service.get(a.allocation_id)


if __name__ == "__main__":
    unittest.main()
