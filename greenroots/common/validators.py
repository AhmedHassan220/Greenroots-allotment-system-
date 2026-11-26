"""Reusable input validation (DRY): one place for every format rule (BR-12).

Each function returns the cleaned value or raises ``ValidationError`` with a
message that can be shown directly to the user. Only modules allowed by the
assessment brief are used (no ``re``), so formats are checked by hand.
"""

from datetime import date

from greenroots.common.errors import ValidationError

_EMAIL_ALLOWED = set("abcdefghijklmnopqrstuvwxyz0123456789.!#$%&'*+-/=?^_`{|}~@")


def require_text(value, field: str, max_length: int = 100, multiline: bool = False) -> str:
    """Return ``value`` stripped of spaces; it must not be empty or too long.

    Single-line text has runs of spaces collapsed. With ``multiline=True`` the
    line breaks are kept and only each line is tidied (fix for defect DEF-01).
    """
    if value is None or not isinstance(value, str):
        raise ValidationError(f"{field} is required.")
    if multiline:
        cleaned = "\n".join(" ".join(line.split()) for line in value.strip().splitlines())
    else:
        cleaned = " ".join(value.split())
    if not cleaned:
        raise ValidationError(f"{field} is required.")
    if len(cleaned) > max_length:
        raise ValidationError(f"{field} must be {max_length} characters or fewer.")
    return cleaned


def optional_text(value, field: str, max_length: int = 500, multiline: bool = False) -> str:
    """Like ``require_text`` but an empty value is allowed and returned as ''."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return ""
    return require_text(value, field, max_length, multiline)


def require_email(value) -> str:
    """Return a lower-case email address in the form local@domain.tld."""
    email = require_text(value, "Email", 254).lower()
    if " " in email or email.count("@") != 1:
        raise ValidationError("Email must look like name@example.com.")
    local, domain = email.split("@")
    labels = domain.split(".")
    if (not local or len(labels) < 2 or any(not label for label in labels)
            or len(labels[-1]) < 2 or not set(email) <= _EMAIL_ALLOWED
            or local.startswith(".") or local.endswith(".") or ".." in email):
        raise ValidationError("Email must look like name@example.com.")
    return email


def require_uk_phone(value) -> str:
    """Return a UK phone number as 11 digits starting with 0 (e.g. 07700900123).

    Spaces, dashes and brackets are ignored and +44 is converted to 0.
    """
    text = require_text(value, "Phone number", 20)
    digits = "".join(ch for ch in text if ch not in " -()")
    if digits.startswith("+44"):
        digits = "0" + digits[3:]
    if not digits.isdigit() or len(digits) != 11 or not digits.startswith("0"):
        raise ValidationError("Phone number must be a UK number with 11 digits, e.g. 07700 900123.")
    return digits


def require_positive_number(value, field: str, maximum: float | None = None) -> float:
    """Return ``value`` as a float greater than zero (and not above ``maximum``)."""
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a number.") from None
    if number != number or number in (float("inf"), float("-inf")):  # NaN or infinity
        raise ValidationError(f"{field} must be a number.")
    if number <= 0:
        raise ValidationError(f"{field} must be greater than zero.")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{field} must not be more than {maximum:g}.")
    return number


def require_int_in_range(value, field: str, minimum: int, maximum: int) -> int:
    """Return ``value`` as an int between ``minimum`` and ``maximum`` inclusive."""
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be a whole number.")
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a whole number.") from None
    if not minimum <= number <= maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}.")
    return number


def require_date(value, field: str = "Date") -> date:
    """Return a ``date``; strings must use the ISO format YYYY-MM-DD."""
    if isinstance(value, date):
        return value
    text = require_text(value, field, 10)
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValidationError(f"{field} must be a valid date in the format YYYY-MM-DD.") from None


def parse_enum(enum_cls, value, field: str):
    """Return the member of ``enum_cls`` matching a member, its name or its value.

    Matching is case-insensitive, so "standard", "STANDARD" and "Standard" all work.
    """
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        wanted = value.strip().lower().replace(" ", "_")
        for member in enum_cls:
            if wanted in (member.name.lower(), str(member.value).lower().replace(" ", "_")):
                return member
    options = ", ".join(str(member.value) for member in enum_cls)
    raise ValidationError(f"{field} must be one of: {options}.")
