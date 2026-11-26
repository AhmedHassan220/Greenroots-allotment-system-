"""Data access layer: in-memory repositories built on Python dicts and lists (no database)."""

from greenroots.data_access.id_generator import IdGenerator
from greenroots.data_access.repository import InMemoryRepository

__all__ = ["IdGenerator", "InMemoryRepository"]
