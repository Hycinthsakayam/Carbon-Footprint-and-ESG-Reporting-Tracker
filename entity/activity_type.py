"""Entity: activity type (electricity, diesel, ...) with its unit and GHG scope."""


class ActivityType:
    def __init__(self, activity_type_id: int | None = None, type_code: str = "", type_name: str = "",
                 unit: str = "", ghg_scope: int = 1):
        self._activity_type_id = activity_type_id
        self._type_code = type_code
        self._type_name = type_name
        self._unit = unit
        self._ghg_scope = ghg_scope

    @property
    def activity_type_id(self) -> int | None:
        return self._activity_type_id

    @activity_type_id.setter
    def activity_type_id(self, value: int | None) -> None:
        self._activity_type_id = value

    @property
    def type_code(self) -> str:
        return self._type_code

    @type_code.setter
    def type_code(self, value: str) -> None:
        self._type_code = value

    @property
    def type_name(self) -> str:
        return self._type_name

    @type_name.setter
    def type_name(self, value: str) -> None:
        self._type_name = value

    @property
    def unit(self) -> str:
        return self._unit

    @unit.setter
    def unit(self, value: str) -> None:
        self._unit = value

    @property
    def ghg_scope(self) -> int:
        return self._ghg_scope

    @ghg_scope.setter
    def ghg_scope(self, value: int) -> None:
        self._ghg_scope = value

    def __repr__(self) -> str:
        return f"ActivityType(activity_type_id={self._activity_type_id}, type_code={self._type_code!r})"
