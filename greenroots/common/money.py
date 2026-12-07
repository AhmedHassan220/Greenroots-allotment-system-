"""Money helpers. All amounts are stored as integer pence (design decision DD-01).

Floats are never used for stored money because values such as 0.1 cannot be
represented exactly in binary, which causes rounding errors in balances.
"""

import math

from greenroots.common.errors import ValidationError


def round_half_up(value: float) -> int:
    """Round to the nearest whole penny, with halves rounded up (2.5 -> 3).

    Python's built-in ``round`` uses banker's rounding (2.5 -> 2), which is
    not what people expect on a bill.
    """
    return int(math.floor(value + 0.5))


def format_pence(pence: int) -> str:
    """Format pence as pounds, e.g. 123456 -> '£1,234.56' and -500 -> '-£5.00'."""
    sign = "-" if pence < 0 else ""
    pounds, rest = divmod(abs(int(pence)), 100)
    return f"{sign}£{pounds:,}.{rest:02d}"


def pence_to_pounds_text(pence: int) -> str:
    """Pence as a plain number of pounds for export files, e.g. 11500 -> '115.00', -250 -> '-2.50'."""
    sign = "-" if pence < 0 else ""
    pounds, rest = divmod(abs(int(pence)), 100)
    return f"{sign}{pounds}.{rest:02d}"


def pounds_to_pence(value) -> int:
    """Convert user input such as '12.50', '£1,200' or 7 into pence (1250, 120000, 700).

    The text is parsed digit by digit instead of through ``float`` so that no
    rounding error can occur. At most two decimal places are accepted.
    """
    if isinstance(value, bool) or value is None:
        raise ValidationError("Amount must be a number of pounds, e.g. 12.50.")
    text = str(value).strip().replace("£", "").replace(",", "").strip()
    if text in ("", "."):
        raise ValidationError("Amount is required, e.g. 12.50.")  # fix for defect DEF-02
    if text.startswith("-"):
        raise ValidationError("Amount must not be negative.")
    whole, _, fraction = text.partition(".")
    if not whole:
        whole = "0"
    if not whole.isdigit() or (fraction and not fraction.isdigit()) or len(fraction) > 2:
        raise ValidationError("Amount must be a number of pounds with up to 2 decimal places, e.g. 12.50.")
    return int(whole) * 100 + int(fraction.ljust(2, "0") or "0")
