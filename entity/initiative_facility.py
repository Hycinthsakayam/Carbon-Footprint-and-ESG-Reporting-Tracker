"""Entity: junction between an initiative and a facility (many-to-many)."""
from datetime import date
from decimal import Decimal


class InitiativeFacility:
    def __init__(self, initiative_id: int | None = None, facility_id: int | None = None,
                 expected_reduction_pct: Decimal = Decimal("0"), assigned_on: date | None = None):
        self._initiative_id = initiative_id
        self._facility_id = facility_id
        self._expected_reduction_pct = expected_reduction_pct
        self._assigned_on = assigned_on

    @property
    def initiative_id(self) -> int | None:
        return self._initiative_id

    @initiative_id.setter
    def initiative_id(self, value: int | None) -> None:
        self._initiative_id = value

    @property
    def facility_id(self) -> int | None:
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value: int | None) -> None:
        self._facility_id = value

    @property
    def expected_reduction_pct(self) -> Decimal:
        return self._expected_reduction_pct

    @expected_reduction_pct.setter
    def expected_reduction_pct(self, value: Decimal) -> None:
        self._expected_reduction_pct = value

    @property
    def assigned_on(self) -> date | None:
        return self._assigned_on

    @assigned_on.setter
    def assigned_on(self, value: date | None) -> None:
        self._assigned_on = value

    def __repr__(self) -> str:
        return (f"InitiativeFacility(initiative_id={self._initiative_id}, facility_id={self._facility_id}, "
                f"expected_reduction_pct={self._expected_reduction_pct})")
