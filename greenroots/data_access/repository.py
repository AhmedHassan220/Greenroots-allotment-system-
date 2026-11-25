"""Generic in-memory repository (data access layer).

One class is reused for every entity type (DRY). Records are kept in a Python
dictionary keyed by ID, so look-ups are O(1). Nothing is written to disk: the
brief requires in-memory data management (FR-I2, FR-I3).
"""

from greenroots.common.errors import NotFoundError, ValidationError


class InMemoryRepository:
    """Stores objects of one type by ID. Iteration order is insertion order."""

    def __init__(self, entity_name: str = "Record") -> None:
        self._entity_name = entity_name
        self._items: dict[str, object] = {}

    @property
    def entity_name(self) -> str:
        return self._entity_name

    def add(self, item_id: str, item: object) -> None:
        if item_id in self._items:
            raise ValidationError(f"{self._entity_name} {item_id} already exists.")
        self._items[item_id] = item

    def get(self, item_id: str) -> object:
        try:
            return self._items[item_id]
        except KeyError:
            raise NotFoundError(f"{self._entity_name} {item_id} was not found.") from None

    def get_all(self) -> list:
        """Return a copy of all records, so callers cannot change the store directly."""
        return list(self._items.values())

    def remove(self, item_id: str) -> object:
        item = self.get(item_id)
        del self._items[item_id]
        return item

    def exists(self, item_id: str) -> bool:
        return item_id in self._items

    def find(self, predicate) -> list:
        """Return every record for which ``predicate(record)`` is true."""
        return [item for item in self._items.values() if predicate(item)]

    def find_first(self, predicate):
        """Return the first matching record, or None."""
        for item in self._items.values():
            if predicate(item):
                return item
        return None

    def count(self) -> int:
        return len(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __contains__(self, item_id: object) -> bool:
        return item_id in self._items
