"""System-generated identifiers (design decision DD-02, business rule BR-11)."""

from greenroots.common.errors import ValidationError


class IdGenerator:
    """Creates unique, readable IDs such as S-0001, P-0012 or TXN-000003.

    A separate counter is kept for each prefix (Pure Fabrication: this class
    exists only to give the responsibility of ID creation a single home).
    """

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}

    def next_id(self, prefix: str, width: int = 4) -> str:
        if not prefix or not prefix.isalpha() or not prefix.isupper():
            raise ValidationError("ID prefix must be upper-case letters, e.g. 'S' or 'TXN'.")
        number = self._counters.get(prefix, 0) + 1
        self._counters[prefix] = number
        return f"{prefix}-{number:0{width}d}"

    def last_number(self, prefix: str) -> int:
        """Return how many IDs have been issued for ``prefix`` (0 if none)."""
        return self._counters.get(prefix, 0)
