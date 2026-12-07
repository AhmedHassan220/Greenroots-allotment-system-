"""Factory pattern: one place decides which kind of plot holder to create."""

from greenroots.common.validators import parse_enum
from greenroots.models.enums import MembershipType
from greenroots.models.plot_holder import ConcessionaryMember, PlotHolder, StandardMember


class PlotHolderFactory:
    """Creates a StandardMember or a ConcessionaryMember from the membership type."""

    @staticmethod
    def create(membership_type, holder_id: str, full_name: str, email: str, phone: str,
               address: str, concession_reason: str = "") -> PlotHolder:
        member_type = parse_enum(MembershipType, membership_type, "Membership type")
        if member_type is MembershipType.CONCESSIONARY:
            return ConcessionaryMember(holder_id, full_name, email, phone, address, concession_reason)
        return StandardMember(holder_id, full_name, email, phone, address)
