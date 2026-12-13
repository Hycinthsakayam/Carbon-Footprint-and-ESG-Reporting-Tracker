"""User-defined exceptions for the Carbon Footprint and ESG Reporting Tracker.

ESGTrackerException is the project base; every specific exception extends it, so
the main module can handle "anything the application raised on purpose" in one place.
"""


class ESGTrackerException(Exception):
    """Base exception for the whole project."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


# ---------- not found ----------
class RecordNotFoundException(ESGTrackerException):
    """A facility, activity type, record, target, initiative or user with the given ID does not exist."""

    def __init__(self, entity_name: str, record_id: object, key_label: str = "ID"):
        super().__init__(f"{entity_name} with {key_label} {record_id} was not found.")
        self.entity_name = entity_name
        self.record_id = record_id


# ---------- business rules ----------
class EmissionFactorNotFoundException(ESGTrackerException):
    """BR1: there is no emission factor for the activity type in the year of the activity."""

    def __init__(self, type_code: str, year: int):
        super().__init__(f"No emission factor for activity type '{type_code}' in {year}. "
                         f"Add the {year} factor first (BR1: the factor of the activity's year is required).")
        self.type_code = type_code
        self.year = year


class UnverifiedEntryException(ESGTrackerException):
    """BR2: the entry is not verified, so it cannot appear in a report."""

    def __init__(self, record_id: int, status: str):
        super().__init__(f"Activity record {record_id} is '{status}'. "
                         f"Only verified entries appear in reports (BR2).")
        self.record_id = record_id
        self.status = status


class InvalidTargetException(ESGTrackerException):
    """BR3: the baseline year must be earlier than the target year."""

    def __init__(self, baseline_year: int, target_year: int):
        super().__init__(f"Baseline year {baseline_year} must be earlier than target year {target_year} (BR3).")
        self.baseline_year = baseline_year
        self.target_year = target_year


class SelfVerificationException(ESGTrackerException):
    """BR4: the person who entered a record cannot verify it."""

    def __init__(self, record_id: int, user_name: str):
        super().__init__(f"{user_name} entered activity record {record_id} and cannot verify it. "
                         f"A different verifier must do it (BR4).")
        self.record_id = record_id
        self.user_name = user_name


# ---------- lifecycle / permissions ----------
class InvalidStatusTransitionException(ESGTrackerException):
    """The Draft -> Submitted -> Verified lifecycle does not allow this change."""

    def __init__(self, record_id: int, current_status: str, action: str):
        super().__init__(f"Cannot {action} activity record {record_id} while it is '{current_status}'.")
        self.record_id = record_id
        self.current_status = current_status
        self.action = action


class UnauthorizedActionException(ESGTrackerException):
    """The logged-in user's role does not allow the action."""


# ---------- data / input ----------
class ValidationException(ESGTrackerException):
    """Empty, badly formatted or out-of-range input."""


class DuplicateRecordException(ESGTrackerException):
    """A UNIQUE rule would be broken (e.g. the same facility code twice)."""


class RecordInUseException(ESGTrackerException):
    """The record cannot be deleted because other records still refer to it."""


class DatabaseConnectionException(ESGTrackerException):
    """The settings file is missing/invalid or a database cannot be reached."""
