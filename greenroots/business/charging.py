"""Maintenance charge rules (FR-E1 to FR-E3, requirements analysis §6).

* Plot rent:              size in m² x 40p
* Concession discount:    50% of the rent for concessionary members (from holder.rent_discount_rate())
* Shared facilities levy: £15.00 per allocation, never discounted
"""

from greenroots.common.money import round_half_up
from greenroots.models.charge import ChargeBreakdown
from greenroots.models.plot_holder import PlotHolder
from greenroots.models.site import Plot


class ChargeCalculator:
    """Works out the annual charge for a plot. The rates are set in one place (DRY)."""

    def __init__(self, rent_per_m2_pence: int = 40, facilities_levy_pence: int = 1500) -> None:
        self.rent_per_m2_pence = rent_per_m2_pence
        self.facilities_levy_pence = facilities_levy_pence

    def calculate(self, plot: Plot, holder: PlotHolder) -> ChargeBreakdown:
        rent = round_half_up(plot.size_m2 * self.rent_per_m2_pence)
        discount = round_half_up(rent * holder.rent_discount_rate())  # polymorphism: no type check needed
        return ChargeBreakdown(rent, self.facilities_levy_pence, discount)
