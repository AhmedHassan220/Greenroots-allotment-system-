"""Site notices and announcements (FR-H1 to FR-H3)."""

from datetime import date

from greenroots.common.errors import ValidationError
from greenroots.common.validators import require_date, require_text
from greenroots.models.enums import AnnouncementCategory


class Announcement:
    """A notice linked to one site by its ID (DD-08)."""

    def __init__(self, announcement_id: str, site_id: str, title: str, description: str,
                 category: AnnouncementCategory, publication_date: date) -> None:
        if not isinstance(category, AnnouncementCategory):
            raise ValidationError("Announcement category is not recognised.")
        self._announcement_id = require_text(announcement_id, "Announcement ID", 20)
        self._site_id = require_text(site_id, "Site ID", 20)
        self._title = require_text(title, "Title", 100)
        self._description = require_text(description, "Description", 1000, multiline=True)
        self._category = category
        self._publication_date = require_date(publication_date, "Publication date")

    @property
    def announcement_id(self) -> str:
        return self._announcement_id

    @property
    def site_id(self) -> str:
        return self._site_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def description(self) -> str:
        return self._description

    @property
    def category(self) -> AnnouncementCategory:
        return self._category

    @property
    def publication_date(self) -> date:
        return self._publication_date

    def update(self, title: str | None = None, description: str | None = None,
               category: AnnouncementCategory | None = None, publication_date: date | None = None) -> None:
        if category is not None and not isinstance(category, AnnouncementCategory):
            raise ValidationError("Announcement category is not recognised.")
        new_title = require_text(title, "Title", 100) if title is not None else self._title
        new_description = (require_text(description, "Description", 1000, multiline=True)
                           if description is not None else self._description)
        new_date = (require_date(publication_date, "Publication date")
                    if publication_date is not None else self._publication_date)
        self._title, self._description = new_title, new_description
        self._category = category if category is not None else self._category
        self._publication_date = new_date

    def summary(self) -> str:
        return f"[{self._publication_date.isoformat()}] {self._category.value}: {self._title}"
