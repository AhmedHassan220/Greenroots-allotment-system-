"""Enumerations used as attribute types by the domain classes.

Each value is the user-facing label, so the interface can display ``member.value``.
"""

from enum import Enum


class PlotStatus(Enum):
    """Occupancy status of a plot (FR-B3)."""
    AVAILABLE = "Available"
    OCCUPIED = "Occupied"
    UNAVAILABLE = "Unavailable"


class MembershipType(Enum):
    """Category of plot holder (FR-C2)."""
    STANDARD = "Standard"
    CONCESSIONARY = "Concessionary"


class AllocationStatus(Enum):
    """Lifecycle of an allocation; ended allocations are kept as history (DD-04)."""
    ACTIVE = "Active"
    ENDED = "Ended"


class ChargeStatus(Enum):
    """Payment status of a maintenance charge (FR-E4)."""
    UNPAID = "Unpaid"
    PART_PAID = "Part-paid"
    PAID = "Paid"


class PaymentMethod(Enum):
    """How a plot holder paid (FR-F1)."""
    CASH = "Cash"
    CARD = "Card"
    BANK_TRANSFER = "Bank Transfer"
    CHEQUE = "Cheque"


class AnnouncementCategory(Enum):
    """Type of site notice (FR-H2)."""
    MAINTENANCE = "Maintenance"
    EVENT = "Event"
    FACILITY_CLOSURE = "Facility Closure"
    GENERAL = "General"
