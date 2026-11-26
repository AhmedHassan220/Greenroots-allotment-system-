"""Shared test helpers. "Today" is fixed so every test gives the same result on any day."""

from datetime import date

from greenroots.app_factory import build_application
from greenroots.business.payment_service import PaymentProcessor

FIXED_TODAY = date(2026, 11, 25)


def fixed_today() -> date:
    return FIXED_TODAY


def make_app(processor: PaymentProcessor | None = None):
    """A fresh, empty application whose clock always says FIXED_TODAY."""
    return build_application(processor=processor, today_provider=fixed_today)


def holder_details(n: int = 1) -> dict:
    """Valid, fictitious plot holder details (example.com, Ofcom drama numbers)."""
    return dict(full_name=f"Test Holder {n}", email=f"holder{n}@example.com",
                phone=f"07700 900{n:03d}", address=f"{n} Test Street, Greenfield")
