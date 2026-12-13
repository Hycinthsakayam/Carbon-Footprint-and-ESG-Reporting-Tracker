"""Fixed value sets used by the entities (they mirror the CHECK constraints in SQL)."""
from enum import StrEnum


class RecordStatus(StrEnum):
    """Lifecycle of an activity record: Draft -> Submitted -> Verified."""
    DRAFT = "Draft"
    SUBMITTED = "Submitted"
    VERIFIED = "Verified"


class UserRole(StrEnum):
    """The three actors of the system."""
    DATA_ENTRY_CLERK = "DATA_ENTRY_CLERK"
    SUSTAINABILITY_ANALYST = "SUSTAINABILITY_ANALYST"
    VERIFIER = "VERIFIER"


class InitiativeStatus(StrEnum):
    PLANNED = "Planned"
    IN_PROGRESS = "InProgress"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
