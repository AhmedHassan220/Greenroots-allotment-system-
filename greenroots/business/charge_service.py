"""Maintenance charges (requirement (e))."""

from greenroots.common.errors import BusinessRuleError
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.business.charging import ChargeCalculator
from greenroots.models.allocation import Allocation
from greenroots.models.charge import MaintenanceCharge


class ChargeService:
    """Creates charges with ChargeCalculator and answers balance questions."""

    def __init__(self, charges: InMemoryRepository, calculator: ChargeCalculator, ids: IdGenerator) -> None:
        self._charges = charges
        self._calculator = calculator
        self._ids = ids

    @property
    def calculator(self) -> ChargeCalculator:
        return self._calculator

    def create_charge(self, allocation: Allocation, charge_year: int | None = None) -> MaintenanceCharge:
        """Create the annual charge for an allocation (DD-05). One charge per allocation per year."""
        year = charge_year if charge_year is not None else allocation.start_date.year
        if self._charges.find_first(lambda c: c.allocation is allocation and c.charge_year == year):
            raise BusinessRuleError(f"Allocation {allocation.allocation_id} already has a charge for {year}.")
        breakdown = self._calculator.calculate(allocation.plot, allocation.plot_holder)
        charge = MaintenanceCharge(self._ids.next_id("CH"), allocation, year, breakdown)
        self._charges.add(charge.charge_id, charge)
        return charge

    def get(self, charge_id: str) -> MaintenanceCharge:
        return self._charges.get(charge_id)

    def list_charges(self, unpaid_only: bool = False) -> list[MaintenanceCharge]:
        if unpaid_only:
            return self._charges.find(lambda c: not c.is_paid())
        return self._charges.get_all()

    def charges_for_allocation(self, allocation_id: str) -> list[MaintenanceCharge]:
        return self._charges.find(lambda c: c.allocation.allocation_id == allocation_id)

    def charges_for_holder(self, holder_id: str) -> list[MaintenanceCharge]:
        return self._charges.find(lambda c: c.allocation.plot_holder.person_id == holder_id)

    def charges_for_site(self, site_id: str) -> list[MaintenanceCharge]:
        return self._charges.find(lambda c: c.allocation.plot.site_id == site_id)

    def outstanding_for_holder(self, holder_id: str) -> int:
        return sum(c.outstanding_pence() for c in self.charges_for_holder(holder_id))

    def outstanding_total(self) -> int:
        return sum(c.outstanding_pence() for c in self._charges.get_all())

    def remove(self, charge_id: str) -> MaintenanceCharge:
        charge = self.get(charge_id)
        if charge.payments:
            raise BusinessRuleError(f"Charge {charge_id} has payments recorded and cannot be removed.")
        return self._charges.remove(charge_id)
