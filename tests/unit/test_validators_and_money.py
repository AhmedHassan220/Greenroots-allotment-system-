"""Class-level tests: validation helpers and money handling (BR-12, NFR-05)."""

import unittest
from datetime import date

from greenroots.common.errors import ValidationError
from greenroots.common.money import format_pence, pounds_to_pence, round_half_up
from greenroots.common.validators import (optional_text, parse_enum, require_date, require_email,
                                          require_int_in_range, require_positive_number, require_text,
                                          require_uk_phone)
from greenroots.models.enums import MembershipType, PaymentMethod


class TestRequireText(unittest.TestCase):
    def test_strips_and_collapses_spaces(self):
        """UT-01 Text input is trimmed and inner spaces collapsed."""
        self.assertEqual(require_text("  Riverside   Allotments ", "Name"), "Riverside Allotments")

    def test_rejects_empty_blank_and_none(self):
        """UT-02 Empty, blank or missing text is rejected."""
        for bad in ("", "   ", None, 42):
            with self.assertRaises(ValidationError):
                require_text(bad, "Name")

    def test_rejects_text_that_is_too_long(self):
        """UT-03 Text longer than the limit is rejected."""
        with self.assertRaises(ValidationError):
            require_text("x" * 101, "Name", 100)

    def test_multiline_text_keeps_line_breaks(self):
        """UT-69 DEF-01 regression: long text keeps its line breaks but trims each line."""
        text = "Water off on Saturday.  \n\n  Use the tap by the gate.  "
        self.assertEqual(require_text(text, "Description", 1000, multiline=True),
                         "Water off on Saturday.\n\nUse the tap by the gate.")

    def test_optional_text_allows_empty(self):
        """UT-04 Optional text returns '' for empty input."""
        self.assertEqual(optional_text("  ", "Description"), "")
        self.assertEqual(optional_text(None, "Description"), "")


class TestEmailAndPhone(unittest.TestCase):
    def test_valid_emails_are_lower_cased(self):
        """UT-05 Valid emails are accepted and lower-cased."""
        self.assertEqual(require_email(" Amira.Khan@Example.COM "), "amira.khan@example.com")
        self.assertEqual(require_email("a+b@mail.example.co.uk"), "a+b@mail.example.co.uk")

    def test_invalid_emails_are_rejected(self):
        """UT-06 Badly formed emails are rejected."""
        for bad in ("amira", "amira@", "@example.com", "a@b", "a@@example.com", "a b@example.com",
                    "a@example.c", "a..b@example.com", ".a@example.com", "a@example..com", "a#b£@example.com"):
            with self.subTest(email=bad), self.assertRaises(ValidationError):
                require_email(bad)

    def test_phone_numbers_are_normalised(self):
        """UT-07 UK numbers are normalised to 11 digits; +44 becomes 0."""
        self.assertEqual(require_uk_phone("07700 900123"), "07700900123")
        self.assertEqual(require_uk_phone("+44 7700 900123"), "07700900123")
        self.assertEqual(require_uk_phone("(020) 7946-0000"), "02079460000")

    def test_invalid_phone_numbers_are_rejected(self):
        """UT-08 Numbers with letters or the wrong length are rejected."""
        for bad in ("0770090012", "077009001234", "17700900123", "07700 9001AB", "hello"):
            with self.subTest(phone=bad), self.assertRaises(ValidationError):
                require_uk_phone(bad)


class TestNumbersDatesAndEnums(unittest.TestCase):
    def test_positive_number_accepts_numeric_strings(self):
        """UT-09 Numbers given as text are converted."""
        self.assertEqual(require_positive_number("125.5", "Size"), 125.5)

    def test_positive_number_rejects_bad_values(self):
        """UT-10 Zero, negative, non-numeric, NaN, booleans and values over the maximum are rejected."""
        for bad in (0, -5, "abc", None, float("nan"), float("inf"), True):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                require_positive_number(bad, "Size")
        with self.assertRaises(ValidationError):
            require_positive_number(6000, "Size", 5000)

    def test_int_in_range(self):
        """UT-11 Whole numbers must be inside the allowed range."""
        self.assertEqual(require_int_in_range("3", "Instalments", 2, 4), 3)
        for bad in (1, 5, "2.5", "x", True):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                require_int_in_range(bad, "Instalments", 2, 4)

    def test_dates_accept_iso_strings_and_date_objects(self):
        """UT-12 Dates can be ISO strings or date objects; other formats are rejected."""
        self.assertEqual(require_date("2026-11-25"), date(2026, 11, 25))
        self.assertEqual(require_date(date(2026, 1, 2)), date(2026, 1, 2))
        for bad in ("25/11/2026", "2026-13-01", "", None):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                require_date(bad)

    def test_parse_enum_by_member_name_or_value(self):
        """UT-13 Enumerations can be chosen by member, name or label, ignoring case."""
        self.assertIs(parse_enum(MembershipType, "standard", "Type"), MembershipType.STANDARD)
        self.assertIs(parse_enum(MembershipType, "CONCESSIONARY", "Type"), MembershipType.CONCESSIONARY)
        self.assertIs(parse_enum(PaymentMethod, "Bank Transfer", "Method"), PaymentMethod.BANK_TRANSFER)
        self.assertIs(parse_enum(PaymentMethod, PaymentMethod.CASH, "Method"), PaymentMethod.CASH)
        with self.assertRaises(ValidationError):
            parse_enum(PaymentMethod, "Bitcoin", "Method")


class TestMoney(unittest.TestCase):
    def test_format_pence(self):
        """UT-14 Pence are shown as pounds with separators."""
        self.assertEqual(format_pence(0), "£0.00")
        self.assertEqual(format_pence(6500), "£65.00")
        self.assertEqual(format_pence(123456789), "£1,234,567.89")
        self.assertEqual(format_pence(-505), "-£5.05")

    def test_pounds_to_pence(self):
        """UT-15 Pound amounts are converted to pence without float errors."""
        self.assertEqual(pounds_to_pence("12.50"), 1250)
        self.assertEqual(pounds_to_pence("£1,200"), 120000)
        self.assertEqual(pounds_to_pence(7), 700)
        self.assertEqual(pounds_to_pence("0.5"), 50)
        self.assertEqual(pounds_to_pence(".07"), 7)
        self.assertEqual(pounds_to_pence("0.29"), 29)  # float(0.29)*100 would give 28.999...

    def test_pounds_to_pence_rejects_bad_input(self):
        """UT-16 Negative, non-numeric or over-precise amounts are rejected."""
        for bad in ("-1", "abc", "1.234", "1.2.3", None, True):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                pounds_to_pence(bad)

    def test_empty_amount_is_rejected(self):
        """UT-68 DEF-02 regression: an empty amount must not be read as £0."""
        for bad in ("", "   ", ".", "£"):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                pounds_to_pence(bad)

    def test_round_half_up(self):
        """UT-17 Half pennies round up (banker's rounding is not used)."""
        self.assertEqual(round_half_up(2.5), 3)
        self.assertEqual(round_half_up(2.4999), 2)
        self.assertEqual(round_half_up(2500.5), 2501)


if __name__ == "__main__":
    unittest.main()
