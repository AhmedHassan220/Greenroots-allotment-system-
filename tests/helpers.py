"""Shared test helpers. "Today" is fixed so every test gives the same result on any day."""

import os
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


def output_folder(test_case, name: str) -> str:
    """A fresh folder for files written by a test; it is deleted again when the test ends.

    ``tempfile`` is not in the brief's list of allowed modules, so ``os`` is used instead.
    """
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_test_output", name)
    _remove_tree(folder)
    os.makedirs(folder)
    test_case.addCleanup(_remove_tree, os.path.dirname(folder))
    return folder


def _remove_tree(folder: str) -> None:
    if not os.path.isdir(folder):
        return
    for root, dirs, files in os.walk(folder, topdown=False):
        for name in files:
            os.remove(os.path.join(root, name))
        for name in dirs:
            os.rmdir(os.path.join(root, name))
    os.rmdir(folder)
