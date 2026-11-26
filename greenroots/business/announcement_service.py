"""Site notices and announcements (requirement (h))."""

from datetime import date

from greenroots.common.validators import parse_enum, require_date
from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository
from greenroots.business.site_service import SiteService
from greenroots.models.announcement import Announcement
from greenroots.models.enums import AnnouncementCategory


class AnnouncementService:
    """Publishes, edits, lists and removes announcements for a site."""

    def __init__(self, announcements: InMemoryRepository, sites: SiteService, ids: IdGenerator,
                 today_provider=date.today) -> None:
        self._announcements = announcements
        self._sites = sites
        self._ids = ids
        self._today = today_provider

    @staticmethod
    def _newest_first(items: list[Announcement]) -> list[Announcement]:
        return sorted(items, key=lambda a: (a.publication_date, a.announcement_id), reverse=True)

    def publish(self, site_id: str, title: str, description: str, category="General",
                publication_date=None) -> Announcement:
        site = self._sites.get_site(site_id)  # the site must exist (FR-H1)
        announcement = Announcement(
            self._ids.next_id("AN"), site.site_id, title, description,
            parse_enum(AnnouncementCategory, category, "Category"),
            require_date(publication_date, "Publication date") if publication_date is not None else self._today())
        self._announcements.add(announcement.announcement_id, announcement)
        return announcement

    def get(self, announcement_id: str) -> Announcement:
        return self._announcements.get(announcement_id)

    def update(self, announcement_id: str, title=None, description=None, category=None,
               publication_date=None) -> Announcement:
        announcement = self.get(announcement_id)
        announcement.update(title, description,
                            parse_enum(AnnouncementCategory, category, "Category") if category is not None else None,
                            require_date(publication_date, "Publication date")
                            if publication_date is not None else None)
        return announcement

    def remove(self, announcement_id: str) -> Announcement:
        return self._announcements.remove(announcement_id)

    def for_site(self, site_id: str) -> list[Announcement]:
        return self._newest_first(self._announcements.find(lambda a: a.site_id == site_id))

    def list_all(self, category=None) -> list[Announcement]:
        if category is None:
            return self._newest_first(self._announcements.get_all())
        wanted = parse_enum(AnnouncementCategory, category, "Category")
        return self._newest_first(self._announcements.find(lambda a: a.category is wanted))

    def remove_for_site(self, site_id: str) -> int:
        """Remove every announcement of a site (used when the site is removed). Returns how many."""
        doomed = self._announcements.find(lambda a: a.site_id == site_id)
        for announcement in doomed:
            self._announcements.remove(announcement.announcement_id)
        return len(doomed)
