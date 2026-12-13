"""Entity: reduction initiative (project) that supports a target."""
from datetime import date
from decimal import Decimal

from entity.enums import InitiativeStatus


class Initiative:
    def __init__(self, initiative_id: int | None = None, initiative_name: str = "", description: str | None = None,
                 target_id: int | None = None, start_date: date | None = None, end_date: date | None = None,
                 budget: Decimal = Decimal("0.00"), initiative_status: str = InitiativeStatus.PLANNED):
        self._initiative_id = initiative_id
        self._initiative_name = initiative_name
        self._description = description
        self._target_id = target_id
        self._start_date = start_date
        self._end_date = end_date
        self._budget = budget
        self._initiative_status = initiative_status

    @property
    def initiative_id(self) -> int | None:
        return self._initiative_id

    @initiative_id.setter
    def initiative_id(self, value: int | None) -> None:
        self._initiative_id = value

    @property
    def initiative_name(self) -> str:
        return self._initiative_name

    @initiative_name.setter
    def initiative_name(self, value: str) -> None:
        self._initiative_name = value

    @property
    def description(self) -> str | None:
        return self._description

    @description.setter
    def description(self, value: str | None) -> None:
        self._description = value

    @property
    def target_id(self) -> int | None:
        return self._target_id

    @target_id.setter
    def target_id(self, value: int | None) -> None:
        self._target_id = value

    @property
    def start_date(self) -> date | None:
        return self._start_date

    @start_date.setter
    def start_date(self, value: date | None) -> None:
        self._start_date = value

    @property
    def end_date(self) -> date | None:
        return self._end_date

    @end_date.setter
    def end_date(self, value: date | None) -> None:
        self._end_date = value

    @property
    def budget(self) -> Decimal:
        return self._budget

    @budget.setter
    def budget(self, value: Decimal) -> None:
        self._budget = value

    @property
    def initiative_status(self) -> str:
        return self._initiative_status

    @initiative_status.setter
    def initiative_status(self, value: str) -> None:
        self._initiative_status = value

    def __repr__(self) -> str:
        return (f"Initiative(initiative_id={self._initiative_id}, initiative_name={self._initiative_name!r}, "
                f"status={self._initiative_status!r})")
