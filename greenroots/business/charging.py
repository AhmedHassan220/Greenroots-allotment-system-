"""Maintenance charge rules (FR-E1 to FR-E3, requirements analysis §6).

Rules (justified in the requirements analysis):
* Plot rent:              size_m2 x rent rate (default 40p per m² per year)
* Concession discount:    plot rent x holder.rent_discount_rate() (50% for concessionary members)
* Shared facilities levy: flat amount per allocation (default £15.00), never discounted,
                          because shared running costs are the same for every plot holder.
"""

from greenroots.common.errors import ValidationError
from greenroots.common.money import round_half_up
from greenroots.models.charge import ChargeBreakdown
from greenroots.models.plot_holder import PlotHolder
from greenroots.models.site import Plot


class ChargeRates:
    """The tariff, held in one place (DRY). It is injected rather than made a
    Singleton so tests can use different rates (design document §6.2)."""

    def __init__(self, rent_per_m2_pence: int = 40, facilities_levy_pence: int = 1500) -> None:
        for name, value in (("Rent per m²", rent_per_m2_pence), ("Facilities levy", facilities_levy_pence)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValidationError(f"{name} must be a whole number of pence, zero or more.")
        self._rent_per_m2_pence = rent_per_m2_pence
        self._facilities_levy_pence = facilities_levy_pence

    @property
    def rent_per_m2_pence(self) -> int:
        return self._rent_per_m2_pence

    @property
    def facilities_levy_pence(self) -> int:
        return self._facilities_levy_pence


class ChargeCalculator:
    """Calculates a charge breakdown. It only calculates (Single Responsibility)."""

    def __init__(self, rates: ChargeRates | None = None) -> None:
        self._rates = rates if rates is not None else ChargeRates()

    @property
    def rates(self) -> ChargeRates:
        return self._rates

    def calculate(self, plot: Plot, holder: PlotHolder) -> ChargeBreakdown:
        rent = round_half_up(plot.size_m2 * self._rates.rent_per_m2_pence)
        discount = round_half_up(rent * holder.rent_discount_rate())  # polymorphic: no type check needed
        return ChargeBreakdown(rent, self._rates.facilities_levy_pence, discount)
