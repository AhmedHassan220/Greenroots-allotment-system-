"""Component tests: user-initiated export through the facade (FR-I3)."""

import csv
import os
import unittest

from greenroots.common.errors import ValidationError
from greenroots.demo_data import load_demo_data
from tests.helpers import FIXED_TODAY, make_app, output_folder


class TestExport(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        load_demo_data(self.app, FIXED_TODAY)
        self.folder = output_folder(self, "export")
        self.events = []
        self.app.subscribe(self.events.append)

    def test_each_report_can_be_exported_to_csv(self):
        """CT-26 Every CSV report has one row per report row; money columns become *_gbp in pounds."""
        expected = {"occupancy": 12, "outstanding_balances": 4, "payment_history": 6, "charges": 7}
        for report, rows in expected.items():
            path, count = self.app.export_report_csv(report, os.path.join(self.folder, report))
            self.assertEqual(count, rows, report)
            with open(path, encoding="utf-8-sig", newline="") as file:
                self.assertEqual(len(list(csv.DictReader(file))), rows, report)
        with open(os.path.join(self.folder, "charges.csv"), encoding="utf-8-sig", newline="") as file:
            first = next(csv.DictReader(file))
        self.assertEqual((first["charge_id"], first["total_gbp"]), ("CH-0001", "115.00"))
        self.assertNotIn("total_pence", first)

    def test_unknown_report_is_rejected_and_no_file_is_written(self):
        """CT-27 An unknown report name raises ValidationError before anything is written."""
        with self.assertRaises(ValidationError):
            self.app.export_report_csv("salaries", os.path.join(self.folder, "x.csv"))
        self.assertEqual(os.listdir(self.folder), [])


if __name__ == "__main__":
    unittest.main()
