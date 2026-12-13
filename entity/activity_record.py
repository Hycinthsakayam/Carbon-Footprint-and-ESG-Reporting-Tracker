"""Entity: one logged activity (quantity of an activity type at a facility on a date)."""
from datetime import date, datetime
from decimal import Decimal

from entity.enums import RecordStatus


class ActivityRecord:
    def __init__(self, record_id: int | None = None, facility_id: int | None = None,
                 activity_type_id: int | None = None, activity_date: date | None = None,
                 quantity: Decimal = Decimal("0"), factor_id: int | None = None,
                 co2e_kg: Decimal = Decimal("0"), record_status: str = RecordStatus.DRAFT,
                 entered_by: int | None = None, entered_at: datetime | None = None,
                 verified_by: int | None = None, verified_at: datetime | None = None,
                 notes: str | None = None):
        self._record_id = record_id
        self._facility_id = facility_id
        self._activity_type_id = activity_type_id
        self._activity_date = activity_date
        self._quantity = quantity
        self._factor_id = factor_id
        self._co2e_kg = co2e_kg
        self._record_status = record_status
        self._entered_by = entered_by
        self._entered_at = entered_at
        self._verified_by = verified_by
        self._verified_at = verified_at
        self._notes = notes

    @property
    def record_id(self) -> int | None:
        return self._record_id

    @record_id.setter
    def record_id(self, value: int | None) -> None:
        self._record_id = value

    @property
    def facility_id(self) -> int | None:
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value: int | None) -> None:
        self._facility_id = value

    @property
    def activity_type_id(self) -> int | None:
        return self._activity_type_id

    @activity_type_id.setter
    def activity_type_id(self, value: int | None) -> None:
        self._activity_type_id = value

    @property
    def activity_date(self) -> date | None:
        return self._activity_date

    @activity_date.setter
    def activity_date(self, value: date | None) -> None:
        self._activity_date = value

    @property
    def quantity(self) -> Decimal:
        return self._quantity

    @quantity.setter
    def quantity(self, value: Decimal) -> None:
        self._quantity = value

    @property
    def factor_id(self) -> int | None:
        return self._factor_id

    @factor_id.setter
    def factor_id(self, value: int | None) -> None:
        self._factor_id = value

    @property
    def co2e_kg(self) -> Decimal:
        return self._co2e_kg

    @co2e_kg.setter
    def co2e_kg(self, value: Decimal) -> None:
        self._co2e_kg = value

    @property
    def record_status(self) -> str:
        return self._record_status

    @record_status.setter
    def record_status(self, value: str) -> None:
        self._record_status = value

    @property
    def entered_by(self) -> int | None:
        return self._entered_by

    @entered_by.setter
    def entered_by(self, value: int | None) -> None:
        self._entered_by = value

    @property
    def entered_at(self) -> datetime | None:
        return self._entered_at

    @entered_at.setter
    def entered_at(self, value: datetime | None) -> None:
        self._entered_at = value

    @property
    def verified_by(self) -> int | None:
        return self._verified_by

    @verified_by.setter
    def verified_by(self, value: int | None) -> None:
        self._verified_by = value

    @property
    def verified_at(self) -> datetime | None:
        return self._verified_at

    @verified_at.setter
    def verified_at(self, value: datetime | None) -> None:
        self._verified_at = value

    @property
    def notes(self) -> str | None:
        return self._notes

    @notes.setter
    def notes(self, value: str | None) -> None:
        self._notes = value

    def __repr__(self) -> str:
        return (f"ActivityRecord(record_id={self._record_id}, facility_id={self._facility_id}, "
                f"activity_type_id={self._activity_type_id}, activity_date={self._activity_date}, "
                f"quantity={self._quantity}, co2e_kg={self._co2e_kg}, status={self._record_status!r})")
