"""Class-level tests: validation helpers and money handling (BR-12, NFR-05)."""

import unittest
from datetime import date

from greenroots.common.errors import ValidationError
from greenroots.common.money import pounds_to_pence, round_half_up
from greenroots.common.validators import (require_date, require_text, require_uk_phone)


class TestRequireText(unittest.TestCase):
    def test_rejects_empty_blank_and_none(self):
        """UT-01 Empty, blank or missing text is rejected."""
        for bad in ("", "   ", None, 42):
            with self.assertRaises(ValidationError):
                require_text(bad, "Name")

    def test_multiline_text_keeps_line_breaks(self):
        """UT-02 DEF-01 regression: long text keeps its line breaks but trims each line."""
        text = "Water off on Saturday.  \n\n  Use the tap by the gate.  "
        self.assertEqual(require_text(text, "Description", 1000, multiline=True),
                         "Water off on Saturday.\n\nUse the tap by the gate.")


class TestEmailAndPhone(unittest.TestCase):
    def test_invalid_phone_numbers_are_rejected(self):
        """UT-03 Numbers with letters or the wrong length are rejected."""
        for bad in ("0770090012", "077009001234", "17700900123", "07700 9001AB", "hello"):
            with self.subTest(phone=bad), self.assertRaises(ValidationError):
                require_uk_phone(bad)


class TestNumbersDatesAndEnums(unittest.TestCase):
    def test_dates_accept_iso_strings_and_date_objects(self):
        """UT-04 Dates can be ISO strings or date objects; other formats are rejected."""
        self.assertEqual(require_date("2026-11-25"), date(2026, 11, 25))
        self.assertEqual(require_date(date(2026, 1, 2)), date(2026, 1, 2))
        for bad in ("25/11/2026", "2026-13-01", "", None):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                require_date(bad)


class TestMoney(unittest.TestCase):
    def test_pounds_to_pence(self):
        """UT-05 Pound amounts are converted to pence without float errors."""
        self.assertEqual(pounds_to_pence("12.50"), 1250)
        self.assertEqual(pounds_to_pence("£1,200"), 120000)
        self.assertEqual(pounds_to_pence(7), 700)
        self.assertEqual(pounds_to_pence("0.5"), 50)
        self.assertEqual(pounds_to_pence(".07"), 7)
        self.assertEqual(pounds_to_pence("0.29"), 29)  # float(0.29)*100 would give 28.999...

    def test_empty_amount_is_rejected(self):
        """UT-06 DEF-02 regression: an empty amount must not be read as £0."""
        for bad in ("", "   ", ".", "£"):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                pounds_to_pence(bad)

    def test_round_half_up(self):
        """UT-07 Half pennies round up (banker's rounding is not used)."""
        self.assertEqual(round_half_up(2.5), 3)
        self.assertEqual(round_half_up(2.4999), 2)
        self.assertEqual(round_half_up(2500.5), 2501)


if __name__ == "__main__":
    unittest.main()
