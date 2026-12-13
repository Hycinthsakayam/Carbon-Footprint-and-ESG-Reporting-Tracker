"""Reusable input validation. Every failure raises ValidationException with a clear message.
Used by the main module (to parse keyboard input) and by the service (to check entity values)."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from exception import ValidationException

MIN_YEAR = 1990
MAX_YEAR = 2100


class Validator:

    @staticmethod
    def require_text(value: str | None, field: str, max_length: int | None = None) -> str:
        text = (value or "").strip()
        if not text:
            raise ValidationException(f"{field} cannot be empty.")
        if max_length is not None and len(text) > max_length:
            raise ValidationException(f"{field} must be at most {max_length} characters.")
        return text

    @staticmethod
    def parse_int(value: str | int | None, field: str, min_value: int | None = None,
                  max_value: int | None = None) -> int:
        if isinstance(value, bool):
            raise ValidationException(f"{field} must be a whole number.")
        if isinstance(value, int):
            number = value
        else:
            text = Validator.require_text(value, field)
            try:
                number = int(text)
            except ValueError:
                raise ValidationException(f"{field} must be a whole number, got '{text}'.") from None
        if min_value is not None and number < min_value:
            raise ValidationException(f"{field} must be at least {min_value}.")
        if max_value is not None and number > max_value:
            raise ValidationException(f"{field} must be at most {max_value}.")
        return number

    @staticmethod
    def parse_decimal(value: str | Decimal | int | None, field: str, min_value: Decimal | None = None,
                      max_value: Decimal | None = None, allow_zero: bool = False) -> Decimal:
        """Parse an exact decimal (never float). Positive by default."""
        if isinstance(value, float):
            raise ValidationException(f"{field} must be given as an exact decimal, not a float.")
        if isinstance(value, (Decimal, int)) and not isinstance(value, bool):
            number = Decimal(value)
        else:
            text = Validator.require_text(value, field).replace(",", "")
            try:
                number = Decimal(text)
            except InvalidOperation:
                raise ValidationException(f"{field} must be a number, got '{text}'.") from None
        if not number.is_finite():
            raise ValidationException(f"{field} must be a finite number.")
        if allow_zero:
            if number < 0:
                raise ValidationException(f"{field} cannot be negative.")
        elif number <= 0:
            raise ValidationException(f"{field} must be greater than zero.")
        if min_value is not None and number < min_value:
            raise ValidationException(f"{field} must be at least {min_value}.")
        if max_value is not None and number > max_value:
            raise ValidationException(f"{field} must be at most {max_value}.")
        return number

    @staticmethod
    def parse_date(value: str | date | None, field: str, allow_future: bool = True) -> date:
        if isinstance(value, datetime):
            result = value.date()
        elif isinstance(value, date):
            result = value
        else:
            text = Validator.require_text(value, field)
            try:
                result = date.fromisoformat(text)
            except ValueError:
                raise ValidationException(f"{field} must be a valid date in YYYY-MM-DD format, got '{text}'.") from None
        if not allow_future and result > date.today():
            raise ValidationException(f"{field} cannot be in the future.")
        if not MIN_YEAR <= result.year <= MAX_YEAR:
            raise ValidationException(f"{field} must be between {MIN_YEAR} and {MAX_YEAR}.")
        return result

    @staticmethod
    def parse_year(value: str | int | None, field: str) -> int:
        return Validator.parse_int(value, field, MIN_YEAR, MAX_YEAR)

    @staticmethod
    def parse_percentage(value: str | Decimal | int | None, field: str) -> Decimal:
        return Validator.parse_decimal(value, field, max_value=Decimal("100"))

    @staticmethod
    def parse_choice(value: str | None, field: str, choices: list[str]) -> str:
        text = Validator.require_text(value, field)
        for choice in choices:
            if choice.lower() == text.lower():
                return choice
        raise ValidationException(f"{field} must be one of: {', '.join(choices)}.")
