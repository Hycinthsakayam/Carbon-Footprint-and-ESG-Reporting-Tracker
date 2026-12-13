"""TC05: lifecycle changes and the CO2e calculation, plus the multi-table transaction and demo A1/A2."""
from datetime import date
from decimal import Decimal

import pytest

from dao import ESGTrackerServiceImpl
from entity import ActivityRecord, Initiative, InitiativeFacility, RecordStatus
from exception import InvalidStatusTransitionException, RecordNotFoundException, UnauthorizedActionException


@pytest.mark.parametrize("quantity, factor, expected", [
    ("50000", "0.716000", "35800.000"),
    ("18000", "2.687000", "48366.000"),
    ("2800", "2.938000", "8226.400"),
    ("333.333", "0.695000", "231.666"),   # 231.666435 rounded half-up to 3 dp
    ("0.005", "0.100000", "0.001"),        # 0.0005 rounds half-up
])
def test_tc05_calculate_co2e(quantity, factor, expected):
    result = ESGTrackerServiceImpl.calculate_co2e(Decimal(quantity), Decimal(factor))
    assert result == Decimal(expected)
    assert isinstance(result, Decimal)


def test_tc05_lifecycle_draft_submitted_verified(service):
    service.login("clerk.rahul")
    record = service.log_activity(ActivityRecord(None, 4, 2, date(2025, 9, 1), Decimal("1200")))
    assert record.record_status == RecordStatus.DRAFT and record.verified_by is None
    assert record.co2e_kg == Decimal("3222.000")          # 1,200 litre x 2.685

    record = service.submit_activity_record(record.record_id)
    assert record.record_status == RecordStatus.SUBMITTED

    service.login("verifier.meera")
    record = service.verify_activity_record(record.record_id)
    assert record.record_status == RecordStatus.VERIFIED
    assert record.verified_at is not None


def test_tc05_invalid_lifecycle_changes_are_rejected(service):
    service.login("verifier.meera")
    with pytest.raises(InvalidStatusTransitionException):
        service.verify_activity_record(12)                # Draft cannot jump to Verified
    with pytest.raises(InvalidStatusTransitionException):
        service.submit_activity_record(1)                 # Verified cannot be submitted again
    record = service.get_activity_record(11)              # Submitted cannot be edited
    with pytest.raises(InvalidStatusTransitionException):
        service.update_activity_record(record)


def test_tc05_return_to_draft_and_non_verifier_blocked(service):
    service.login("clerk.anita")
    with pytest.raises(UnauthorizedActionException):
        service.verify_activity_record(22)                # clerks cannot verify
    service.login("verifier.james")
    record = service.return_activity_record_to_draft(22)
    assert record.record_status == RecordStatus.DRAFT


def test_tc05_editing_a_draft_recalculates_with_new_year_factor(service):
    service.login("clerk.anita")
    record = service.get_activity_record(17)              # Draft, 5,000 litre diesel 2025
    record.activity_date = date(2024, 3, 12)
    updated = service.update_activity_record(record)
    assert updated.co2e_kg == Decimal("13430.000")        # 5,000 x 2.686 (2024 factor)


def test_demo_a1_same_quantity_two_years_different_factors(service):
    service.login("clerk.rahul")
    r2023 = service.log_activity(ActivityRecord(None, 3, 1, date(2023, 10, 1), Decimal("10000")))
    r2024 = service.log_activity(ActivityRecord(None, 3, 1, date(2024, 10, 1), Decimal("10000")))
    assert r2023.co2e_kg == Decimal("7160.000")
    assert r2024.co2e_kg == Decimal("7080.000")
    assert r2023.factor_id != r2024.factor_id


def test_demo_a2_unverified_entry_missing_until_other_person_verifies(service):
    def blr_2025_q3():
        return [r for r in service.report_emissions_by_facility_quarter(2025)
                if r["facility_code"] == "BLR-OFF" and r["activity_quarter"] == 3]

    service.login("clerk.rahul")
    record = service.log_activity(ActivityRecord(None, 3, 1, date(2025, 7, 15), Decimal("40000")))
    service.submit_activity_record(record.record_id)
    assert blr_2025_q3() == []
    service.login("verifier.james")
    service.verify_activity_record(record.record_id)
    assert blr_2025_q3()[0]["total_co2e_kg"] == Decimal("27800.000")   # 40,000 x 0.695


def test_transaction_commits_initiative_and_links(service):
    service.login("analyst.priya")
    new_id = service.add_initiative(
        Initiative(None, "Heat Pump Pilot", "Gas boiler replacement", 1, date(2026, 1, 1), None,
                   Decimal("2200000.00")),
        [InitiativeFacility(None, 1, Decimal("6.5")), InitiativeFacility(None, 5, Decimal("2"))])
    assert len(service.list_initiative_facilities(new_id)) == 2


def test_transaction_rolls_back_when_a_link_fails(service):
    service.login("analyst.priya")
    with pytest.raises(RecordNotFoundException):
        service.add_initiative(
            Initiative(None, "Broken Initiative", None, 1, date(2026, 1, 1), None, Decimal("1000.00")),
            [InitiativeFacility(None, 1, Decimal("5")), InitiativeFacility(None, 999, Decimal("5"))])
    assert all(i.initiative_name != "Broken Initiative" for i in service.list_initiatives())
    assert len(service.list_initiatives()) == 5
