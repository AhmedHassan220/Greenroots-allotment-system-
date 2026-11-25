"""Plot holders. Membership rules are polymorphic (Strategy via polymorphism):
services ask a holder for its limits instead of checking its type with if/else,
so a new membership category only needs a new subclass (Open/Closed Principle).
"""

from abc import ABC, abstractmethod

from greenroots.common.validators import require_text
from greenroots.models.enums import MembershipType
from greenroots.models.person import Person


class PlotHolder(Person, ABC):
    """A registered member who can rent allotment plots."""

    def __init__(self, person_id: str, full_name: str, email: str, phone: str, address: str) -> None:
        super().__init__(person_id, full_name, email, phone)
        self._address = require_text(address, "Address", 200)

    @property
    def address(self) -> str:
        return self._address

    def update_address(self, address: str) -> None:
        self._address = require_text(address, "Address", 200)

    @abstractmethod
    def membership_type(self) -> MembershipType:
        """Return the membership category."""

    @abstractmethod
    def max_active_plots(self) -> int:
        """Return how many plots this holder may hold at the same time (BR-04)."""

    @abstractmethod
    def rent_discount_rate(self) -> float:
        """Return the discount on plot rent as a fraction between 0 and 1."""

    def role(self) -> str:
        return "Plot Holder"

    def membership_label(self) -> str:
        return self.membership_type().value


class StandardMember(PlotHolder):
    """Pays the full plot rent and may hold up to two plots."""

    MAX_ACTIVE_PLOTS = 2
    DISCOUNT_RATE = 0.0

    def membership_type(self) -> MembershipType:
        return MembershipType.STANDARD

    def max_active_plots(self) -> int:
        return self.MAX_ACTIVE_PLOTS

    def rent_discount_rate(self) -> float:
        return self.DISCOUNT_RATE


class ConcessionaryMember(PlotHolder):
    """Receives 50% off plot rent (e.g. senior, student, low income) and may hold one plot."""

    MAX_ACTIVE_PLOTS = 1
    DISCOUNT_RATE = 0.5

    def __init__(self, person_id: str, full_name: str, email: str, phone: str, address: str,
                 concession_reason: str) -> None:
        super().__init__(person_id, full_name, email, phone, address)
        self._concession_reason = require_text(concession_reason, "Concession reason")

    @property
    def concession_reason(self) -> str:
        return self._concession_reason

    def update_concession_reason(self, reason: str) -> None:
        self._concession_reason = require_text(reason, "Concession reason")

    def membership_type(self) -> MembershipType:
        return MembershipType.CONCESSIONARY

    def max_active_plots(self) -> int:
        return self.MAX_ACTIVE_PLOTS

    def rent_discount_rate(self) -> float:
        return self.DISCOUNT_RATE
