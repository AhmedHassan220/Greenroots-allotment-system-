"""People in the system: the abstract ``Person`` base class and ``SiteManager``."""

from abc import ABC, abstractmethod

from greenroots.common.validators import require_email, require_text, require_uk_phone


class Person(ABC):
    """Identity and contact details shared by plot holders and site managers.

    Attributes are private and exposed through read-only properties; changes go
    through ``update_contact`` so the object can never hold invalid data.
    """

    def __init__(self, person_id: str, full_name: str, email: str, phone: str) -> None:
        self._person_id = require_text(person_id, "ID", 20)
        self._full_name = require_text(full_name, "Full name")
        self._email = require_email(email)
        self._phone = require_uk_phone(phone)

    @property
    def person_id(self) -> str:
        return self._person_id

    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def email(self) -> str:
        return self._email

    @property
    def phone(self) -> str:
        return self._phone

    def update_contact(self, full_name: str | None = None, email: str | None = None,
                       phone: str | None = None) -> None:
        """Change any of the contact details. All values are validated before any
        is changed, so a failed update leaves the object exactly as it was."""
        new_name = require_text(full_name, "Full name") if full_name is not None else self._full_name
        new_email = require_email(email) if email is not None else self._email
        new_phone = require_uk_phone(phone) if phone is not None else self._phone
        self._full_name, self._email, self._phone = new_name, new_email, new_phone

    @abstractmethod
    def role(self) -> str:
        """Return the person's role in the association."""

    def __str__(self) -> str:
        return f"{self._full_name} ({self._person_id})"


class SiteManager(Person):
    """A person responsible for the day-to-day running of one or more sites."""

    def role(self) -> str:
        return "Site Manager"
