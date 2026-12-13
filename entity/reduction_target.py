"""Entity: emissions reduction target (facility-level, or company-wide when facility_id is None)."""
from decimal import Decimal


class ReductionTarget:
    def __init__(self, target_id: int | None = None, target_name: str = "", facility_id: int | None = None,
                 baseline_year: int = 0, target_year: int = 0, reduction_pct: Decimal = Decimal("0"),
                 created_by: int | None = None):
        self._target_id = target_id
        self._target_name = target_name
        self._facility_id = facility_id
        self._baseline_year = baseline_year
        self._target_year = target_year
        self._reduction_pct = reduction_pct
        self._created_by = created_by

    @property
    def target_id(self) -> int | None:
        return self._target_id

    @target_id.setter
    def target_id(self, value: int | None) -> None:
        self._target_id = value

    @property
    def target_name(self) -> str:
        return self._target_name

    @target_name.setter
    def target_name(self, value: str) -> None:
        self._target_name = value

    @property
    def facility_id(self) -> int | None:
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value: int | None) -> None:
        self._facility_id = value

    @property
    def baseline_year(self) -> int:
        return self._baseline_year

    @baseline_year.setter
    def baseline_year(self, value: int) -> None:
        self._baseline_year = value

    @property
    def target_year(self) -> int:
        return self._target_year

    @target_year.setter
    def target_year(self, value: int) -> None:
        self._target_year = value

    @property
    def reduction_pct(self) -> Decimal:
        return self._reduction_pct

    @reduction_pct.setter
    def reduction_pct(self, value: Decimal) -> None:
        self._reduction_pct = value

    @property
    def created_by(self) -> int | None:
        return self._created_by

    @created_by.setter
    def created_by(self, value: int | None) -> None:
        self._created_by = value

    def __repr__(self) -> str:
        return (f"ReductionTarget(target_id={self._target_id}, target_name={self._target_name!r}, "
                f"baseline_year={self._baseline_year}, target_year={self._target_year})")
