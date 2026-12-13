"""Entity: facility (a site whose activity is recorded)."""


class Facility:
    def __init__(self, facility_id: int | None = None, facility_code: str = "", facility_name: str = "",
                 facility_type: str = "", city: str = "", country: str = "", is_active: bool = True):
        self._facility_id = facility_id
        self._facility_code = facility_code
        self._facility_name = facility_name
        self._facility_type = facility_type
        self._city = city
        self._country = country
        self._is_active = is_active

    @property
    def facility_id(self) -> int | None:
        return self._facility_id

    @facility_id.setter
    def facility_id(self, value: int | None) -> None:
        self._facility_id = value

    @property
    def facility_code(self) -> str:
        return self._facility_code

    @facility_code.setter
    def facility_code(self, value: str) -> None:
        self._facility_code = value

    @property
    def facility_name(self) -> str:
        return self._facility_name

    @facility_name.setter
    def facility_name(self, value: str) -> None:
        self._facility_name = value

    @property
    def facility_type(self) -> str:
        return self._facility_type

    @facility_type.setter
    def facility_type(self, value: str) -> None:
        self._facility_type = value

    @property
    def city(self) -> str:
        return self._city

    @city.setter
    def city(self, value: str) -> None:
        self._city = value

    @property
    def country(self) -> str:
        return self._country

    @country.setter
    def country(self, value: str) -> None:
        self._country = value

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        self._is_active = value

    def __repr__(self) -> str:
        return f"Facility(facility_id={self._facility_id}, facility_code={self._facility_code!r})"
