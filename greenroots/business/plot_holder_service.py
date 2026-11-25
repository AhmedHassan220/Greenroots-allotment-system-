"""Plot holder registration and records (requirement (c))."""

from greenroots.common.errors import ValidationError
from greenroots.common.validators import parse_enum, require_email
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.business.factories import PlotHolderFactory
from greenroots.models.enums import MembershipType
from greenroots.models.plot_holder import ConcessionaryMember, PlotHolder


class PlotHolderService:
    """Registers, finds, updates and removes plot holders."""

    def __init__(self, holders: InMemoryRepository, ids: IdGenerator, factory=PlotHolderFactory) -> None:
        self._holders = holders
        self._ids = ids
        self._factory = factory

    def _check_unique_email(self, email: str, ignore_id: str | None = None) -> None:
        clean = require_email(email)
        if self._holders.find_first(lambda h: h.email == clean and h.person_id != ignore_id):
            raise ValidationError(f"A plot holder with the email {clean} is already registered.")

    def register(self, membership_type, full_name: str, email: str, phone: str, address: str,
                 concession_reason: str = "") -> PlotHolder:
        self._check_unique_email(email)
        holder = self._factory.create(membership_type, self._ids.next_id("H"), full_name, email, phone,
                                      address, concession_reason)
        self._holders.add(holder.person_id, holder)
        return holder

    def get(self, holder_id: str) -> PlotHolder:
        return self._holders.get(holder_id)

    def list_holders(self, membership_type=None) -> list[PlotHolder]:
        if membership_type is None:
            return self._holders.get_all()
        wanted = parse_enum(MembershipType, membership_type, "Membership type")
        return self._holders.find(lambda h: h.membership_type() is wanted)

    def search(self, text: str) -> list[PlotHolder]:
        """Case-insensitive search by ID, name or email."""
        needle = (text or "").strip().lower()
        if not needle:
            return self.list_holders()
        return self._holders.find(lambda h: needle in h.full_name.lower() or needle in h.email
                                  or needle in h.person_id.lower())

    def update(self, holder_id: str, full_name=None, email=None, phone=None, address=None,
               concession_reason=None) -> PlotHolder:
        holder = self.get(holder_id)
        if email is not None:
            self._check_unique_email(email, ignore_id=holder_id)
        if concession_reason is not None and not isinstance(holder, ConcessionaryMember):
            raise ValidationError("Only concessionary members have a concession reason.")
        holder.update_contact(full_name, email, phone)
        if address is not None:
            holder.update_address(address)
        if concession_reason is not None:
            holder.update_concession_reason(concession_reason)
        return holder

    def remove(self, holder_id: str) -> PlotHolder:
        """Remove the record. The facade checks BR-08 (no active plot or debt) first."""
        return self._holders.remove(holder_id)
