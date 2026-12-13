"""Exception layer: user-defined exceptions."""
from exception.esg_exceptions import (
    DatabaseConnectionException,
    DuplicateRecordException,
    EmissionFactorNotFoundException,
    ESGTrackerException,
    InvalidStatusTransitionException,
    InvalidTargetException,
    RecordInUseException,
    RecordNotFoundException,
    SelfVerificationException,
    UnauthorizedActionException,
    UnverifiedEntryException,
    ValidationException,
)

__all__ = [
    "ESGTrackerException", "RecordNotFoundException", "EmissionFactorNotFoundException",
    "UnverifiedEntryException", "InvalidTargetException", "SelfVerificationException",
    "InvalidStatusTransitionException", "UnauthorizedActionException", "ValidationException",
    "DuplicateRecordException", "RecordInUseException", "DatabaseConnectionException",
]
