"""Optional, user-initiated export of reports to CSV files (FR-I3).

Data stays in memory; a file is written only when the user asks. Exports contain personal
data, so the default ``exports/`` folder is excluded from Git (NFR-07).
"""

import csv
import os

from greenroots.common.errors import DataExportError


class DataExporter:
    """Writes report rows (a list of dicts) to a CSV file. It knows nothing about allotments."""

    def export_csv(self, path: str, rows: list[dict], columns: list[str] | None = None) -> str:
        """Write ``rows`` (a list of dicts) as CSV with a header row and return the full path.

        ``columns`` fixes the column order; by default it is the keys of the first row.
        Opening the file with ``utf-8-sig`` lets Excel show the £ sign correctly.
        """
        full_path = self._prepare(path, ".csv")
        header = list(columns) if columns else (list(rows[0]) if rows else [])
        try:
            with open(full_path, "w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=header, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
        except (OSError, ValueError) as error:
            raise DataExportError(f"Could not write {full_path}: {error}") from None
        return full_path

    @staticmethod
    def _prepare(path: str, extension: str) -> str:
        """Check the path, add the extension if missing and create the folder if needed."""
        text = str(path or "").strip()
        if not text:
            raise DataExportError("Please choose a file name for the export.")
        if not text.lower().endswith(extension):
            text += extension
        full_path = os.path.abspath(text)
        folder = os.path.dirname(full_path)
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as error:
            raise DataExportError(f"Could not create the folder {folder}: {error}") from None
        return full_path
