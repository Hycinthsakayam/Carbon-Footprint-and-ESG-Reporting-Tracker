"""Entity: emission factor of an activity type for one year (kg CO2e per unit)."""
from decimal import Decimal


class EmissionFactor:
    def __init__(self, factor_id: int | None = None, activity_type_id: int | None = None,
                 factor_year: int = 0, kg_co2e_per_unit: Decimal = Decimal("0"), source: str = ""):
        self._factor_id = factor_id
        self._activity_type_id = activity_type_id
        self._factor_year = factor_year
        self._kg_co2e_per_unit = kg_co2e_per_unit
        self._source = source

    @property
    def factor_id(self) -> int | None:
        return self._factor_id

    @factor_id.setter
    def factor_id(self, value: int | None) -> None:
        self._factor_id = value

    @property
    def activity_type_id(self) -> int | None:
        return self._activity_type_id

    @activity_type_id.setter
    def activity_type_id(self, value: int | None) -> None:
        self._activity_type_id = value

    @property
    def factor_year(self) -> int:
        return self._factor_year

    @factor_year.setter
    def factor_year(self, value: int) -> None:
        self._factor_year = value

    @property
    def kg_co2e_per_unit(self) -> Decimal:
        return self._kg_co2e_per_unit

    @kg_co2e_per_unit.setter
    def kg_co2e_per_unit(self, value: Decimal) -> None:
        self._kg_co2e_per_unit = value

    @property
    def source(self) -> str:
        return self._source

    @source.setter
    def source(self, value: str) -> None:
        self._source = value

    def __repr__(self) -> str:
        return (f"EmissionFactor(factor_id={self._factor_id}, activity_type_id={self._activity_type_id}, "
                f"factor_year={self._factor_year}, kg_co2e_per_unit={self._kg_co2e_per_unit})")
