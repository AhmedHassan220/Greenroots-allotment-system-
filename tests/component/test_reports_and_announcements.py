"""Component tests: AnnouncementService and ReportService (requirements (g) and (h))."""

import unittest
from datetime import timedelta

from tests.helpers import FIXED_TODAY, holder_details, make_app


class TestAnnouncementService(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.service = self.app.announcements
        self.site = self.app.add_site("Riverside", "Riverside Lane")
        self.other = self.app.add_site("Oakfield", "Oakfield Road")

    def test_lists_are_newest_first_and_filtered(self):
        """CT-21 FR-H3: lists are newest first and can be filtered by site and category."""
        old = self.service.publish(self.site.site_id, "Old", "Text", "Event", FIXED_TODAY - timedelta(days=9))
        new = self.service.publish(self.site.site_id, "New", "Text", "Maintenance", FIXED_TODAY)
        elsewhere = self.service.publish(self.other.site_id, "Other", "Text", "Event", FIXED_TODAY - timedelta(days=1))
        self.assertEqual(self.service.for_site(self.site.site_id), [new, old])
        self.assertEqual(self.service.list_all(), [new, elsewhere, old])
        self.assertEqual(self.service.list_all("event"), [elsewhere, old])

    def test_description_keeps_paragraphs(self):
        """CT-22 DEF-01 regression: announcement descriptions keep their line breaks."""
        notice = self.service.publish(self.site.site_id, "Water off", "Line one.\nLine two.")
        self.assertEqual(notice.description, "Line one.\nLine two.")


class TestReportService(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        a = self.app
        manager = a.add_site_manager("Ahmad", "ahmad@gmail.com", "07700900012")
        self.site = a.add_site("Riverside", "Riverside Lane", manager_id=manager.person_id)
        a.add_facility(self.site.site_id, "Water supply")
        self.p = [a.add_plot(self.site.site_id, size, f"Row {i}") for i, size in enumerate((250, 125, 125, 62.5))]
        a.set_plot_available(self.p[3].plot_id, False)
        self.std = a.register_plot_holder("standard", **holder_details(1))
        self.con = a.register_plot_holder("concessionary", **holder_details(2), concession_reason="Senior")
        a.register_plot_holder("standard", **holder_details(3))
        _, self.c1 = a.allocate_plot(self.std.person_id, self.p[0].plot_id, FIXED_TODAY - timedelta(days=30))
        _, self.c2 = a.allocate_plot(self.con.person_id, self.p[1].plot_id, FIXED_TODAY - timedelta(days=20))
        a.record_payment(self.c2.charge_id, "Cash")
        a.publish_announcement(self.site.site_id, "Water off", "Saturday morning", "Facility Closure")

    def test_system_overview(self):
        """CT-23 FR-G1/G2/G5: headline counts and money totals."""
        o = self.app.system_overview()
        self.assertEqual((o["sites"], o["plots"], o["occupied"], o["available"], o["unavailable"]), (1, 4, 2, 1, 1))
        self.assertEqual((o["plot_holders"], o["active_allocations"], o["occupancy_rate"]), (3, 2, 50.0))
        self.assertEqual((o["charged_pence"], o["paid_pence"], o["outstanding_pence"]), (15500, 4000, 11500))

    def test_outstanding_balances_and_holder_details(self):
        """CT-24 FR-G3/G5: only holders who owe money are listed, largest first."""
        self.assertEqual(self.app.outstanding_balances(),
                         [{"holder_id": self.std.person_id, "name": self.std.full_name,
                           "membership": "Standard", "outstanding_pence": 11500}])
        details = self.app.plot_holder_report(self.con.person_id)
        self.assertEqual((details["membership"], details["max_plots"], details["outstanding_pence"]),
                         ("Concessionary", 1, 0))
        self.assertEqual(details["allocations"][0]["plot_id"], self.p[1].plot_id)

    def test_site_summary(self):
        """CT-25 FR-G6: a summary for one site."""
        s = self.app.site_summary(self.site.site_id)
        self.assertEqual((s["manager"], s["facilities"], s["plots"], s["total_area_m2"]),
                         ("Ahmad", ["Water supply"], 4, 562.5))
        self.assertEqual(s["plot_holders"], sorted([self.std.full_name, self.con.full_name]))
        self.assertEqual(s["outstanding_pence"], 11500)
        self.assertEqual(len(s["announcements"]), 1)


if __name__ == "__main__":
    unittest.main()
