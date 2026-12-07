"""Custom exception hierarchy for the GreenRoots system (design decision DD-06).

Business code raises these exceptions instead of returning error codes, so an
error can never be ignored by accident. The presentation layer catches the
base class ``GreenRootsError`` and shows ``str(error)`` as a friendly message.
"""


class GreenRootsError(Exception):
    """Base class for every expected error in the application."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(GreenRootsError):
    """Input data is missing, has the wrong format or is out of range."""


class NotFoundError(GreenRootsError):
    """A record with the requested identifier does not exist."""


class BusinessRuleError(GreenRootsError):
    """The request is valid data but breaks a business rule (BR-xx)."""


class PlotUnavailableError(BusinessRuleError):
    """BR-01: the plot is occupied or unavailable, so it cannot be allocated."""


class AllocationLimitError(BusinessRuleError):
    """BR-04: the plot holder already holds the maximum number of plots."""


class PaymentError(BusinessRuleError):
    """A payment is invalid, does not match the plan, or was declined."""


class DataExportError(GreenRootsError):
    """An export file could not be written (e.g. the folder is missing or read-only)."""
