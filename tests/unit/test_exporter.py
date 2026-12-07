"""Class-level tests for the optional CSV exporter."""

import os
import unittest

from greenroots.common.errors import DataExportError, GreenRootsError
from greenroots.data_access import DataExporter
from tests.helpers import output_folder


class TestDataExporter(unittest.TestCase):
    def setUp(self):
        self.exporter = DataExporter()
        self.folder = output_folder(self, "exporter")

    def test_csv_has_a_header_in_column_order(self):
        """UT-24 CSV rows are written under a header in the given column order; extra keys are ignored."""
        rows = [{"id": "H-0001", "name": "Bilal Ahmed", "owed_gbp": "65.00", "extra": "x"},
                {"id": "H-0002", "name": "Usman Ali", "owed_gbp": "38.34", "extra": "y"}]
        path = self.exporter.export_csv(os.path.join(self.folder, "balances.csv"), rows, ["id", "name", "owed_gbp"])
        with open(path, encoding="utf-8-sig") as file:
            lines = file.read().splitlines()
        self.assertEqual(lines, ["id,name,owed_gbp", "H-0001,Bilal Ahmed,65.00", "H-0002,Usman Ali,38.34"])

    def test_file_errors_become_friendly_export_errors(self):
        """UT-25 A missing file name or an impossible path raises DataExportError (a GreenRootsError), never OSError."""
        with self.assertRaises(DataExportError):
            self.exporter.export_csv("  ", [])
        blocker = os.path.join(self.folder, "not_a_folder.txt")
        with open(blocker, "w", encoding="utf-8") as file:
            file.write("x")
        with self.assertRaises(GreenRootsError):
            self.exporter.export_csv(os.path.join(blocker, "report.csv"), [{"a": 1}])
        taken = os.path.join(self.folder, "taken.csv")
        os.makedirs(taken)                       # a folder where the file should go: open() fails
        with self.assertRaises(DataExportError):
            self.exporter.export_csv(taken, [{"a": 1}])


if __name__ == "__main__":
    unittest.main()
