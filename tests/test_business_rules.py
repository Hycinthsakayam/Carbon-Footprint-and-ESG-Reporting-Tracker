"""TC01-TC04: business rules BR1-BR4, one allowed case and one rejected case each."""
from datetime import date
from decimal import Decimal

import pytest

from entity import ActivityRecord, RecordStatus, ReductionTarget
from exception import (EmissionFactorNotFoundException, InvalidTargetException, SelfVerificationException,
                       UnverifiedEntryException)


def new_record(facility_id=3, activity_type_id=1, activity_date=date(2024, 6, 20), quantity="50000"):
    return ActivityRecord(None, facility_id, activity_type_id, activity_date, Decimal(quantity))


# ---------- TC01 / BR1: the factor of the activity's year is used ----------
def test_tc01_br1_allowed_uses_factor_of_activity_year(service):
    service.login("clerk.anita")
    saved = service.log_activity(new_record(activity_date=date(2024, 6, 20)))
    factor_2024 = service.get_factor_for_year(1, 2024)
    assert saved.factor_id == factor_2024.factor_id
    assert saved.co2e_kg == Decimal("35400.000")          # 50,000 kWh x 0.708


def test_tc01_br1_rejected_when_no_factor_for_that_year(service):
    service.login("clerk.anita")
    with pytest.raises(EmissionFactorNotFoundException):
        service.log_activity(new_record(activity_date=date(2022, 6, 20)))  # no 2022 factor
    assert len(service.list_activity_records()) == 32                       # nothing saved


# ---------- TC02 / BR2: only verified entries appear in reports ----------
def test_tc02_br2_allowed_verified_entry_is_reported(service):
    row = service.get_verified_record(1)
    assert row["co2e_kg"] == Decimal("300720.000")
    r1 = service.report_emissions_by_facility_quarter(2023)
    assert any(r["facility_code"] == "CHN-PLT" and r["activity_quarter"] == 1 for r in r1)


def test_tc02_br2_rejected_unverified_entry_is_not_reported(service):
    with pytest.raises(UnverifiedEntryException):
        service.get_verified_record(11)                   # record 11 is only Submitted
    r1 = service.report_emissions_by_facility_quarter(2025)
    assert not any(r["facility_code"] == "CHN-PLT" and r["activity_quarter"] == 3 for r in r1)


# ---------- TC03 / BR3: baseline year earlier than target year ----------
def test_tc03_br3_allowed_baseline_before_target(service):
    service.login("analyst.priya")
    new_id = service.add_reduction_target(ReductionTarget(None, "Hyderabad lab -10% by 2027", 5, 2024, 2027,
                                                          Decimal("10")))
    saved = service.get_reduction_target(new_id)
    assert (saved.baseline_year, saved.target_year) == (2024, 2027)


@pytest.mark.parametrize("baseline_year, target_year", [(2026, 2026), (2027, 2025)])
def test_tc03_br3_rejected_baseline_not_before_target(service, baseline_year, target_year):
    service.login("analyst.priya")
    with pytest.raises(InvalidTargetException):
        service.add_reduction_target(ReductionTarget(None, "Bad target", None, baseline_year, target_year,
                                                     Decimal("10")))
    assert len(service.list_reduction_targets()) == 5


# ---------- TC04 / BR4: the person who entered a record cannot verify it ----------
def _entered_and_submitted_by(service, user_name):
    service.login(user_name)
    record = service.log_activity(new_record())
    service.submit_activity_record(record.record_id)
    return record.record_id


def test_tc04_br4_allowed_different_person_verifies(service):
    record_id = _entered_and_submitted_by(service, "verifier.james")
    service.login("verifier.meera")
    verified = service.verify_activity_record(record_id)
    assert verified.record_status == RecordStatus.VERIFIED
    assert verified.verified_by == service.current_user.user_id


def test_tc04_br4_rejected_same_person_verifies(service):
    record_id = _entered_and_submitted_by(service, "verifier.james")
    with pytest.raises(SelfVerificationException):
        service.verify_activity_record(record_id)
    assert service.get_activity_record(record_id).record_status == RecordStatus.SUBMITTED
