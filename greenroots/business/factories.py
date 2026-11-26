"""Factory pattern: one place decides which PlotHolder subclass to create."""

from greenroots.common.validators import parse_enum
from greenroots.models.enums import MembershipType
from greenroots.models.plot_holder import ConcessionaryMember, PlotHolder, StandardMember


class PlotHolderFactory:
    """Creates the correct member subclass from a membership type.

    New membership categories are added with ``register`` instead of editing an
    if/elif chain, which keeps the factory open for extension (OCP).
    """

    _builders = {
        MembershipType.STANDARD:
            lambda holder_id, name, email, phone, address, reason:
                StandardMember(holder_id, name, email, phone, address),
        MembershipType.CONCESSIONARY:
            lambda holder_id, name, email, phone, address, reason:
                ConcessionaryMember(holder_id, name, email, phone, address, reason),
    }

    @classmethod
    def register(cls, membership_type: MembershipType, builder) -> None:
        """Register a builder function for a (new) membership type."""
        cls._builders[membership_type] = builder

    @classmethod
    def create(cls, membership_type, holder_id: str, full_name: str, email: str, phone: str,
               address: str, concession_reason: str = "") -> PlotHolder:
        member_type = parse_enum(MembershipType, membership_type, "Membership type")
        builder = cls._builders[member_type]
        return builder(holder_id, full_name, email, phone, address, concession_reason)
