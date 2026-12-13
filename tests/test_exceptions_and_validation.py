"""TC07: IDs that do not exist raise the not-found exception.  TC08: empty or invalid input is rejected."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from entity import ActivityRecord, Facility
from exception import (DuplicateRecordException, ESGTrackerException, RecordInUseException,
                       RecordNotFoundException, UnauthorizedActionException, ValidationException)
from util import Validator


# ---------- TC07: not found ----------
@pytest.mark.parametrize("call", [
    lambda s: s.get_facility(9999),
    lambda s: s.get_activity_type(9999),
    lambda s: s.get_emission_factor(9999),
    lambda s: s.get_activity_record(9999),
    lambda s: s.get_reduction_target(9999),
    lambda s: s.get_initiative(9999),
    lambda s: s.login("nobody"),
])
def test_tc07_unknown_id_raises_not_found(service, call):
    with pytest.raises(RecordNotFoundException):
        call(service)


def test_tc07_verify_unknown_record_raises_not_found(service):
    service.login("verifier.meera")
    with pytest.raises(RecordNotFoundException):
        service.verify_activity_record(9999)


def test_duplicate_and_in_use_rules(service):
    service.login("clerk.anita")
    with pytest.raises(DuplicateRecordException):
        service.add_facility(Facility(None, "CHN-PLT", "Copy", "Office", "Chennai", "India"))
    with pytest.raises(RecordInUseException):
        service.delete_facility(1)                         # has activity records


def test_all_exceptions_share_the_project_base():
    for exc in (RecordNotFoundException("X", 1), ValidationException("x"), DuplicateRecordException("x")):
        assert isinstance(exc, ESGTrackerException)


# ---------- TC08: validation ----------
@pytest.mark.parametrize("call", [
    lambda: Validator.require_text("   ", "Name"),
    lambda: Validator.parse_int("abc", "ID"),
    lambda: Validator.parse_decimal("-5", "Quantity"),
    lambda: Validator.parse_decimal("0", "Quantity"),
    lambda: Validator.parse_decimal("ten", "Quantity"),
    lambda: Validator.parse_decimal(1.5, "Quantity"),      # floats are refused
    lambda: Validator.parse_date("2024-13-01", "Date"),
    lambda: Validator.parse_year("1800", "Year"),
    lambda: Validator.parse_percentage("150", "Reduction %"),
])
def test_tc08_invalid_input_rejected(call):
    with pytest.raises(ValidationException):
        call()


def test_tc08_service_rejects_empty_and_invalid_values(service):
    service.login("clerk.anita")
    with pytest.raises(ValidationException):
        service.add_facility(Facility(None, "NEW-01", "", "Office", "Delhi", "India"))
    with pytest.raises(ValidationException):
        service.log_activity(ActivityRecord(None, 1, 1, date(2024, 1, 1), Decimal("0")))
    with pytest.raises(ValidationException):
        service.log_activity(ActivityRecord(None, 1, 1, date.today() + timedelta(days=5), Decimal("10")))


def test_actions_need_a_logged_in_user(service):
    with pytest.raises(UnauthorizedActionException):
        service.add_facility(Facility(None, "NEW-01", "New", "Office", "Delhi", "India"))
