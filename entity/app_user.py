"""Entity: application user (Data Entry Clerk, Sustainability Analyst or Verifier)."""


class AppUser:
    def __init__(self, user_id: int | None = None, user_name: str = "", full_name: str = "",
                 user_role: str = "", is_active: bool = True):
        self._user_id = user_id
        self._user_name = user_name
        self._full_name = full_name
        self._user_role = user_role
        self._is_active = is_active

    @property
    def user_id(self) -> int | None:
        return self._user_id

    @user_id.setter
    def user_id(self, value: int | None) -> None:
        self._user_id = value

    @property
    def user_name(self) -> str:
        return self._user_name

    @user_name.setter
    def user_name(self, value: str) -> None:
        self._user_name = value

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = value

    @property
    def user_role(self) -> str:
        return self._user_role

    @user_role.setter
    def user_role(self, value: str) -> None:
        self._user_role = value

    @property
    def is_active(self) -> bool:
        return self._is_active

    @is_active.setter
    def is_active(self, value: bool) -> None:
        self._is_active = value

    def __repr__(self) -> str:
        return f"AppUser(user_id={self._user_id}, user_name={self._user_name!r}, user_role={self._user_role!r})"
