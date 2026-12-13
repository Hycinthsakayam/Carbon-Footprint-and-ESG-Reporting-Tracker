"""Service implementation: SQL Server access with parameterised queries (pyodbc),
business rules BR1-BR4, the activity lifecycle, and MongoDB logging via ActivityLogDao."""
from datetime import date, datetime, time
from decimal import ROUND_HALF_UP, Decimal

import pyodbc

from dao.activity_log_dao import ActivityLogDao
from dao.esg_tracker_service import ESGTrackerService
from entity import (ActivityRecord, ActivityType, AppUser, EmissionFactor, Facility, Initiative,
                    InitiativeFacility, InitiativeStatus, RecordStatus, ReductionTarget, UserRole)
from exception import (DatabaseConnectionException, DuplicateRecordException, EmissionFactorNotFoundException,
                       ESGTrackerException, InvalidStatusTransitionException, InvalidTargetException,
                       RecordInUseException, RecordNotFoundException, SelfVerificationException,
                       UnauthorizedActionException, UnverifiedEntryException, ValidationException)
from util.db_conn_util import DBConnUtil
from util.validator import Validator

CO2E_PRECISION = Decimal("0.001")


class ESGTrackerServiceImpl(ESGTrackerService):
    # class-level connection obtained from the connection class
    connection: pyodbc.Connection | None = None

    # lifecycle: (action, current status) -> new status
    _TRANSITIONS: dict[tuple[str, str], str] = {
        ("submit", RecordStatus.DRAFT): RecordStatus.SUBMITTED,
        ("verify", RecordStatus.SUBMITTED): RecordStatus.VERIFIED,
        ("return to draft", RecordStatus.SUBMITTED): RecordStatus.DRAFT,
    }

    def __init__(self, activity_log_dao: ActivityLogDao | None = None):
        ESGTrackerServiceImpl.connection = DBConnUtil.get_connection()
        self._log_dao = activity_log_dao if activity_log_dao is not None else ActivityLogDao()
        self._current_user: AppUser | None = None
        self.last_log_warning: str | None = None

    # =================================================================
    # low-level helpers (every statement is parameterised and closed)
    # =================================================================
    @property
    def _conn(self) -> pyodbc.Connection:
        return ESGTrackerServiceImpl.connection

    def _fetch_all(self, sql: str, params: tuple = ()) -> list[pyodbc.Row]:
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except pyodbc.Error as ex:
            raise DatabaseConnectionException(f"Database error: {ex.args[-1]}") from ex
        finally:
            cursor.close()

    def _fetch_one(self, sql: str, params: tuple = ()) -> pyodbc.Row | None:
        rows = self._fetch_all(sql, params)
        return rows[0] if rows else None

    def _fetch_dicts(self, sql: str, params: tuple = ()) -> list[dict]:
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, params)
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except pyodbc.Error as ex:
            raise DatabaseConnectionException(f"Database error: {ex.args[-1]}") from ex
        finally:
            cursor.close()

    def _execute(self, sql: str, params: tuple = (), *, duplicate_message: str = "",
                 in_use_message: str = "") -> int:
        """Run one INSERT/UPDATE/DELETE in its own transaction. Returns the row count."""
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, params)
            count = cursor.rowcount
            self._conn.commit()
            return count
        except pyodbc.Error as ex:
            self._conn.rollback()
            raise self._translate_error(ex, duplicate_message, in_use_message) from ex
        finally:
            cursor.close()

    def _insert_returning_id(self, sql: str, params: tuple, *, duplicate_message: str = "") -> int:
        """Run an INSERT ... OUTPUT INSERTED.<id> statement and commit it."""
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, params)
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            return new_id
        except pyodbc.Error as ex:
            self._conn.rollback()
            raise self._translate_error(ex, duplicate_message, "") from ex
        finally:
            cursor.close()

    @staticmethod
    def _translate_error(ex: pyodbc.Error, duplicate_message: str, in_use_message: str) -> ESGTrackerException:
        text = str(ex)
        if "(2627)" in text or "(2601)" in text:
            return DuplicateRecordException(duplicate_message or "This record already exists.")
        if "(547)" in text:
            if "DELETE statement" in text:
                return RecordInUseException(in_use_message or "The record is still used by other records.")
            return ValidationException("The data breaks a database rule (a referenced record is missing "
                                       "or a value is out of range).")
        return DatabaseConnectionException(f"Database error: {ex.args[-1]}")

    def _log(self, operation: str, entity: str, record_id: int | str, details: dict) -> None:
        """Write one MongoDB document for a successful operation. The SQL work is already committed,
        so a MongoDB outage is reported as a warning instead of undoing the operation."""
        self.last_log_warning = None
        performed_by = self._current_user.user_name if self._current_user else "system"
        try:
            self._log_dao.insert_log(operation, entity, record_id, performed_by, details)
        except DatabaseConnectionException as ex:
            self.last_log_warning = ex.message

    def _require_user(self) -> AppUser:
        if self._current_user is None:
            raise UnauthorizedActionException("No user is logged in. Log in first.")
        return self._current_user

    def _require_verifier(self) -> AppUser:
        user = self._require_user()
        if user.user_role != UserRole.VERIFIER:
            raise UnauthorizedActionException(
                f"{user.user_name} is a {user.user_role}; only a VERIFIER can verify or return entries.")
        return user

    # =================================================================
    # row -> entity mappers
    # =================================================================
    @staticmethod
    def _to_user(row: pyodbc.Row) -> AppUser:
        return AppUser(row.user_id, row.user_name, row.full_name, row.user_role, bool(row.is_active))

    @staticmethod
    def _to_facility(row: pyodbc.Row) -> Facility:
        return Facility(row.facility_id, row.facility_code, row.facility_name, row.facility_type,
                        row.city, row.country, bool(row.is_active))

    @staticmethod
    def _to_activity_type(row: pyodbc.Row) -> ActivityType:
        return ActivityType(row.activity_type_id, row.type_code, row.type_name, row.unit, int(row.ghg_scope))

    @staticmethod
    def _to_factor(row: pyodbc.Row) -> EmissionFactor:
        return EmissionFactor(row.factor_id, row.activity_type_id, int(row.factor_year),
                              row.kg_co2e_per_unit, row.source)

    @staticmethod
    def _to_record(row: pyodbc.Row) -> ActivityRecord:
        return ActivityRecord(row.record_id, row.facility_id, row.activity_type_id, row.activity_date,
                              row.quantity, row.factor_id, row.co2e_kg, row.record_status, row.entered_by,
                              row.entered_at, row.verified_by, row.verified_at, row.notes)

    @staticmethod
    def _to_target(row: pyodbc.Row) -> ReductionTarget:
        return ReductionTarget(row.target_id, row.target_name, row.facility_id, int(row.baseline_year),
                               int(row.target_year), row.reduction_pct, row.created_by)

    @staticmethod
    def _to_initiative(row: pyodbc.Row) -> Initiative:
        return Initiative(row.initiative_id, row.initiative_name, row.description, row.target_id,
                          row.start_date, row.end_date, row.budget, row.initiative_status)

    # =================================================================
    # users / session
    # =================================================================
    def login(self, user_name: str) -> AppUser:
        name = Validator.require_text(user_name, "User name")
        row = self._fetch_one("SELECT user_id, user_name, full_name, user_role, is_active "
                              "FROM dbo.app_user WHERE user_name = ?", (name,))
        if row is None:
            raise RecordNotFoundException("User", name, "user name")
        user = self._to_user(row)
        if not user.is_active:
            raise UnauthorizedActionException(f"User {name} is inactive.")
        self._current_user = user
        self._log("LOGIN", "app_user", user.user_id, {"user_role": user.user_role})
        return user

    @property
    def current_user(self) -> AppUser | None:
        return self._current_user

    def list_users(self) -> list[AppUser]:
        rows = self._fetch_all("SELECT user_id, user_name, full_name, user_role, is_active "
                               "FROM dbo.app_user ORDER BY user_id")
        return [self._to_user(r) for r in rows]

    def _get_user(self, user_id: int) -> AppUser:
        row = self._fetch_one("SELECT user_id, user_name, full_name, user_role, is_active "
                              "FROM dbo.app_user WHERE user_id = ?", (user_id,))
        if row is None:
            raise RecordNotFoundException("User", user_id)
        return self._to_user(row)

    # =================================================================
    # FR1: facilities
    # =================================================================
    def _validate_facility(self, facility: Facility) -> None:
        facility.facility_code = Validator.require_text(facility.facility_code, "Facility code", 20).upper()
        facility.facility_name = Validator.require_text(facility.facility_name, "Facility name", 100)
        facility.facility_type = Validator.require_text(facility.facility_type, "Facility type", 50)
        facility.city = Validator.require_text(facility.city, "City", 60)
        facility.country = Validator.require_text(facility.country, "Country", 60)

    def add_facility(self, facility: Facility) -> int:
        self._require_user()
        self._validate_facility(facility)
        new_id = self._insert_returning_id(
            "INSERT INTO dbo.facility (facility_code, facility_name, facility_type, city, country, is_active) "
            "OUTPUT INSERTED.facility_id VALUES (?, ?, ?, ?, ?, ?)",
            (facility.facility_code, facility.facility_name, facility.facility_type, facility.city,
             facility.country, 1 if facility.is_active else 0),
            duplicate_message=f"Facility code '{facility.facility_code}' already exists.")
        facility.facility_id = new_id
        self._log("ADD_FACILITY", "facility", new_id,
                  {"facility_code": facility.facility_code, "facility_name": facility.facility_name})
        return new_id

    def get_facility(self, facility_id: int) -> Facility:
        row = self._fetch_one("SELECT facility_id, facility_code, facility_name, facility_type, city, country, "
                              "is_active FROM dbo.facility WHERE facility_id = ?", (facility_id,))
        if row is None:
            raise RecordNotFoundException("Facility", facility_id)
        return self._to_facility(row)

    def list_facilities(self) -> list[Facility]:
        rows = self._fetch_all("SELECT facility_id, facility_code, facility_name, facility_type, city, country, "
                               "is_active FROM dbo.facility ORDER BY facility_id")
        return [self._to_facility(r) for r in rows]

    def update_facility(self, facility: Facility) -> None:
        self._require_user()
        self.get_facility(facility.facility_id)
        self._validate_facility(facility)
        self._execute(
            "UPDATE dbo.facility SET facility_code = ?, facility_name = ?, facility_type = ?, city = ?, "
            "country = ?, is_active = ? WHERE facility_id = ?",
            (facility.facility_code, facility.facility_name, facility.facility_type, facility.city,
             facility.country, 1 if facility.is_active else 0, facility.facility_id),
            duplicate_message=f"Facility code '{facility.facility_code}' already exists.")
        self._log("UPDATE_FACILITY", "facility", facility.facility_id,
                  {"facility_code": facility.facility_code, "facility_name": facility.facility_name,
                   "is_active": facility.is_active})

    def delete_facility(self, facility_id: int) -> None:
        self._require_user()
        facility = self.get_facility(facility_id)
        self._execute("DELETE FROM dbo.facility WHERE facility_id = ?", (facility_id,),
                      in_use_message=f"Facility {facility.facility_code} has activity records, targets or "
                                     f"initiatives and cannot be deleted. Mark it inactive instead.")
        self._log("DELETE_FACILITY", "facility", facility_id, {"facility_code": facility.facility_code})

    # =================================================================
    # FR1: activity types
    # =================================================================
    def _validate_activity_type(self, activity_type: ActivityType) -> None:
        activity_type.type_code = Validator.require_text(activity_type.type_code, "Type code", 20).upper()
        activity_type.type_name = Validator.require_text(activity_type.type_name, "Type name", 100)
        activity_type.unit = Validator.require_text(activity_type.unit, "Unit", 20)
        activity_type.ghg_scope = Validator.parse_int(activity_type.ghg_scope, "GHG scope", 1, 3)

    def add_activity_type(self, activity_type: ActivityType) -> int:
        self._require_user()
        self._validate_activity_type(activity_type)
        new_id = self._insert_returning_id(
            "INSERT INTO dbo.activity_type (type_code, type_name, unit, ghg_scope) "
            "OUTPUT INSERTED.activity_type_id VALUES (?, ?, ?, ?)",
            (activity_type.type_code, activity_type.type_name, activity_type.unit, activity_type.ghg_scope),
            duplicate_message=f"Activity type code '{activity_type.type_code}' already exists.")
        activity_type.activity_type_id = new_id
        self._log("ADD_ACTIVITY_TYPE", "activity_type", new_id,
                  {"type_code": activity_type.type_code, "unit": activity_type.unit,
                   "ghg_scope": activity_type.ghg_scope})
        return new_id

    def get_activity_type(self, activity_type_id: int) -> ActivityType:
        row = self._fetch_one("SELECT activity_type_id, type_code, type_name, unit, ghg_scope "
                              "FROM dbo.activity_type WHERE activity_type_id = ?", (activity_type_id,))
        if row is None:
            raise RecordNotFoundException("Activity type", activity_type_id)
        return self._to_activity_type(row)

    def list_activity_types(self) -> list[ActivityType]:
        rows = self._fetch_all("SELECT activity_type_id, type_code, type_name, unit, ghg_scope "
                               "FROM dbo.activity_type ORDER BY activity_type_id")
        return [self._to_activity_type(r) for r in rows]

    def update_activity_type(self, activity_type: ActivityType) -> None:
        self._require_user()
        self.get_activity_type(activity_type.activity_type_id)
        self._validate_activity_type(activity_type)
        self._execute(
            "UPDATE dbo.activity_type SET type_code = ?, type_name = ?, unit = ?, ghg_scope = ? "
            "WHERE activity_type_id = ?",
            (activity_type.type_code, activity_type.type_name, activity_type.unit, activity_type.ghg_scope,
             activity_type.activity_type_id),
            duplicate_message=f"Activity type code '{activity_type.type_code}' already exists.")
        self._log("UPDATE_ACTIVITY_TYPE", "activity_type", activity_type.activity_type_id,
                  {"type_code": activity_type.type_code, "unit": activity_type.unit})

    def delete_activity_type(self, activity_type_id: int) -> None:
        self._require_user()
        activity_type = self.get_activity_type(activity_type_id)
        self._execute("DELETE FROM dbo.activity_type WHERE activity_type_id = ?", (activity_type_id,),
                      in_use_message=f"Activity type {activity_type.type_code} has emission factors or "
                                     f"activity records and cannot be deleted.")
        self._log("DELETE_ACTIVITY_TYPE", "activity_type", activity_type_id,
                  {"type_code": activity_type.type_code})

    # =================================================================
    # FR2: emission factors by year
    # =================================================================
    _FACTOR_COLUMNS = "factor_id, activity_type_id, factor_year, kg_co2e_per_unit, source"

    def _validate_factor(self, factor: EmissionFactor) -> ActivityType:
        activity_type = self.get_activity_type(factor.activity_type_id)
        factor.factor_year = Validator.parse_year(factor.factor_year, "Factor year")
        factor.kg_co2e_per_unit = Validator.parse_decimal(factor.kg_co2e_per_unit, "kg CO2e per unit",
                                                          max_value=Decimal("999999.999999"))
        factor.source = Validator.require_text(factor.source, "Source", 150)
        return activity_type

    def add_emission_factor(self, factor: EmissionFactor) -> int:
        self._require_user()
        activity_type = self._validate_factor(factor)
        new_id = self._insert_returning_id(
            "INSERT INTO dbo.emission_factor (activity_type_id, factor_year, kg_co2e_per_unit, source) "
            "OUTPUT INSERTED.factor_id VALUES (?, ?, ?, ?)",
            (factor.activity_type_id, factor.factor_year, factor.kg_co2e_per_unit, factor.source),
            duplicate_message=f"A {factor.factor_year} factor for {activity_type.type_code} already exists. "
                              f"Update it instead.")
        factor.factor_id = new_id
        self._log("ADD_EMISSION_FACTOR", "emission_factor", new_id,
                  {"type_code": activity_type.type_code, "factor_year": factor.factor_year,
                   "kg_co2e_per_unit": factor.kg_co2e_per_unit})
        return new_id

    def get_emission_factor(self, factor_id: int) -> EmissionFactor:
        row = self._fetch_one(f"SELECT {self._FACTOR_COLUMNS} FROM dbo.emission_factor WHERE factor_id = ?",
                              (factor_id,))
        if row is None:
            raise RecordNotFoundException("Emission factor", factor_id)
        return self._to_factor(row)

    def get_factor_for_year(self, activity_type_id: int, year: int) -> EmissionFactor:
        """BR1: the factor used is the one for the activity type in the year of the activity."""
        activity_type = self.get_activity_type(activity_type_id)
        row = self._fetch_one(f"SELECT {self._FACTOR_COLUMNS} FROM dbo.emission_factor "
                              "WHERE activity_type_id = ? AND factor_year = ?", (activity_type_id, year))
        if row is None:
            raise EmissionFactorNotFoundException(activity_type.type_code, year)
        return self._to_factor(row)

    def list_emission_factors(self, year: int | None = None) -> list[EmissionFactor]:
        if year is None:
            rows = self._fetch_all(f"SELECT {self._FACTOR_COLUMNS} FROM dbo.emission_factor "
                                   "ORDER BY activity_type_id, factor_year")
        else:
            rows = self._fetch_all(f"SELECT {self._FACTOR_COLUMNS} FROM dbo.emission_factor "
                                   "WHERE factor_year = ? ORDER BY activity_type_id", (year,))
        return [self._to_factor(r) for r in rows]

    def update_emission_factor(self, factor: EmissionFactor) -> None:
        """Changes the factor for future calculations. Existing records keep the CO2e they were
        calculated with (snapshot), so verified figures in reports do not move."""
        self._require_user()
        existing = self.get_emission_factor(factor.factor_id)
        if factor.activity_type_id != existing.activity_type_id or factor.factor_year != existing.factor_year:
            raise ValidationException("The activity type and year of a factor cannot be changed; "
                                      "add a new factor instead.")
        activity_type = self._validate_factor(factor)
        self._execute("UPDATE dbo.emission_factor SET kg_co2e_per_unit = ?, source = ? WHERE factor_id = ?",
                      (factor.kg_co2e_per_unit, factor.source, factor.factor_id))
        self._log("UPDATE_EMISSION_FACTOR", "emission_factor", factor.factor_id,
                  {"type_code": activity_type.type_code, "factor_year": factor.factor_year,
                   "old_value": existing.kg_co2e_per_unit, "new_value": factor.kg_co2e_per_unit})

    def delete_emission_factor(self, factor_id: int) -> None:
        self._require_user()
        factor = self.get_emission_factor(factor_id)
        self._execute("DELETE FROM dbo.emission_factor WHERE factor_id = ?", (factor_id,),
                      in_use_message=f"Emission factor {factor_id} was used by activity records and "
                                     f"cannot be deleted.")
        self._log("DELETE_EMISSION_FACTOR", "emission_factor", factor_id,
                  {"activity_type_id": factor.activity_type_id, "factor_year": factor.factor_year})

    # =================================================================
    # FR3: activity data and CO2e
    # =================================================================
    _RECORD_COLUMNS = ("record_id, facility_id, activity_type_id, activity_date, quantity, factor_id, co2e_kg, "
                       "record_status, entered_by, entered_at, verified_by, verified_at, notes")

    @staticmethod
    def calculate_co2e(quantity: Decimal, kg_co2e_per_unit: Decimal) -> Decimal:
        """CO2e (kg) = quantity x emission factor, rounded half-up to 3 decimals. Exact Decimal maths."""
        quantity = Validator.parse_decimal(quantity, "Quantity")
        kg_co2e_per_unit = Validator.parse_decimal(kg_co2e_per_unit, "Emission factor")
        return (quantity * kg_co2e_per_unit).quantize(CO2E_PRECISION, rounding=ROUND_HALF_UP)

    def _prepare_record(self, record: ActivityRecord) -> EmissionFactor:
        """Validate the record's inputs and calculate its CO2e with the factor of its year (BR1)."""
        facility = self.get_facility(Validator.parse_int(record.facility_id, "Facility ID", 1))
        if not facility.is_active:
            raise ValidationException(f"Facility {facility.facility_code} is inactive.")
        record.activity_type_id = Validator.parse_int(record.activity_type_id, "Activity type ID", 1)
        record.activity_date = Validator.parse_date(record.activity_date, "Activity date", allow_future=False)
        record.quantity = Validator.parse_decimal(record.quantity, "Quantity",
                                                  max_value=Decimal("999999999999999.999"))
        if record.quantity != record.quantity.quantize(CO2E_PRECISION):
            raise ValidationException("Quantity can have at most 3 decimal places.")
        if record.notes is not None:
            record.notes = record.notes.strip()[:255] or None
        factor = self.get_factor_for_year(record.activity_type_id, record.activity_date.year)
        record.factor_id = factor.factor_id
        record.co2e_kg = self.calculate_co2e(record.quantity, factor.kg_co2e_per_unit)
        return factor

    def log_activity(self, record: ActivityRecord) -> ActivityRecord:
        user = self._require_user()
        factor = self._prepare_record(record)
        record.record_status = RecordStatus.DRAFT
        record.entered_by = user.user_id
        record.verified_by = None
        record.verified_at = None
        new_id = self._insert_returning_id(
            "INSERT INTO dbo.activity_record (facility_id, activity_type_id, activity_date, quantity, factor_id, "
            "co2e_kg, record_status, entered_by, notes) OUTPUT INSERTED.record_id "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (record.facility_id, record.activity_type_id, record.activity_date, record.quantity,
             record.factor_id, record.co2e_kg, str(record.record_status), record.entered_by, record.notes))
        saved = self.get_activity_record(new_id)
        self._log("LOG_ACTIVITY", "activity_record", new_id,
                  {"facility_id": saved.facility_id, "activity_type_id": saved.activity_type_id,
                   "activity_date": saved.activity_date, "quantity": saved.quantity,
                   "factor_year": factor.factor_year, "kg_co2e_per_unit": factor.kg_co2e_per_unit,
                   "co2e_kg": saved.co2e_kg, "status": saved.record_status})
        return saved

    def get_activity_record(self, record_id: int) -> ActivityRecord:
        row = self._fetch_one(f"SELECT {self._RECORD_COLUMNS} FROM dbo.activity_record WHERE record_id = ?",
                              (record_id,))
        if row is None:
            raise RecordNotFoundException("Activity record", record_id)
        return self._to_record(row)

    def list_activity_records(self, status: str | None = None) -> list[ActivityRecord]:
        if status is None:
            rows = self._fetch_all(f"SELECT {self._RECORD_COLUMNS} FROM dbo.activity_record ORDER BY record_id")
        else:
            status = Validator.parse_choice(status, "Status", [s.value for s in RecordStatus])
            rows = self._fetch_all(f"SELECT {self._RECORD_COLUMNS} FROM dbo.activity_record "
                                   "WHERE record_status = ? ORDER BY record_id", (status,))
        return [self._to_record(r) for r in rows]

    def update_activity_record(self, record: ActivityRecord) -> ActivityRecord:
        """Only a Draft can be edited. CO2e is recalculated with the factor of the (new) year."""
        self._require_user()
        existing = self.get_activity_record(record.record_id)
        if existing.record_status != RecordStatus.DRAFT:
            raise InvalidStatusTransitionException(existing.record_id, existing.record_status, "edit")
        factor = self._prepare_record(record)
        self._execute(
            "UPDATE dbo.activity_record SET facility_id = ?, activity_type_id = ?, activity_date = ?, quantity = ?, "
            "factor_id = ?, co2e_kg = ?, notes = ? WHERE record_id = ? AND record_status = 'Draft'",
            (record.facility_id, record.activity_type_id, record.activity_date, record.quantity,
             record.factor_id, record.co2e_kg, record.notes, record.record_id))
        saved = self.get_activity_record(record.record_id)
        self._log("UPDATE_ACTIVITY", "activity_record", saved.record_id,
                  {"old_quantity": existing.quantity, "new_quantity": saved.quantity,
                   "old_co2e_kg": existing.co2e_kg, "new_co2e_kg": saved.co2e_kg,
                   "factor_year": factor.factor_year})
        return saved

    def delete_activity_record(self, record_id: int) -> None:
        self._require_user()
        existing = self.get_activity_record(record_id)
        if existing.record_status != RecordStatus.DRAFT:
            raise InvalidStatusTransitionException(record_id, existing.record_status, "delete")
        self._execute("DELETE FROM dbo.activity_record WHERE record_id = ? AND record_status = 'Draft'",
                      (record_id,))
        self._log("DELETE_ACTIVITY", "activity_record", record_id,
                  {"quantity": existing.quantity, "co2e_kg": existing.co2e_kg})

    # =================================================================
    # FR5: lifecycle Draft -> Submitted -> Verified
    # =================================================================
    def _next_status(self, record: ActivityRecord, action: str) -> str:
        new_status = self._TRANSITIONS.get((action, record.record_status))
        if new_status is None:
            raise InvalidStatusTransitionException(record.record_id, record.record_status, action)
        return new_status

    def submit_activity_record(self, record_id: int) -> ActivityRecord:
        self._require_user()
        record = self.get_activity_record(record_id)
        new_status = self._next_status(record, "submit")
        self._execute("UPDATE dbo.activity_record SET record_status = ? "
                      "WHERE record_id = ? AND record_status = ?",
                      (str(new_status), record_id, str(record.record_status)))
        self._log("SUBMIT_ACTIVITY", "activity_record", record_id,
                  {"from_status": record.record_status, "to_status": new_status, "co2e_kg": record.co2e_kg})
        return self.get_activity_record(record_id)

    def verify_activity_record(self, record_id: int) -> ActivityRecord:
        verifier = self._require_verifier()
        record = self.get_activity_record(record_id)
        new_status = self._next_status(record, "verify")
        if record.entered_by == verifier.user_id:  # BR4
            raise SelfVerificationException(record_id, verifier.user_name)
        rows = self._execute(
            "UPDATE dbo.activity_record SET record_status = ?, verified_by = ?, verified_at = SYSDATETIME() "
            "WHERE record_id = ? AND record_status = 'Submitted' AND entered_by <> ?",
            (str(new_status), verifier.user_id, record_id, verifier.user_id))
        if rows == 0:  # changed by someone else in the meantime
            current = self.get_activity_record(record_id)
            raise InvalidStatusTransitionException(record_id, current.record_status, "verify")
        entered_by = self._get_user(record.entered_by)
        self._log("VERIFY_ACTIVITY", "activity_record", record_id,
                  {"entered_by": entered_by.user_name, "verified_by": verifier.user_name,
                   "co2e_kg": record.co2e_kg})
        return self.get_activity_record(record_id)

    def return_activity_record_to_draft(self, record_id: int) -> ActivityRecord:
        verifier = self._require_verifier()
        record = self.get_activity_record(record_id)
        new_status = self._next_status(record, "return to draft")
        self._execute("UPDATE dbo.activity_record SET record_status = ? "
                      "WHERE record_id = ? AND record_status = 'Submitted'",
                      (str(new_status), record_id))
        self._log("RETURN_ACTIVITY", "activity_record", record_id,
                  {"returned_by": verifier.user_name, "from_status": record.record_status,
                   "to_status": new_status})
        return self.get_activity_record(record_id)

    def get_verified_record(self, record_id: int) -> dict:
        """BR2: a record can be read for reporting only once it is verified."""
        record = self.get_activity_record(record_id)
        if record.record_status != RecordStatus.VERIFIED:
            raise UnverifiedEntryException(record_id, record.record_status)
        rows = self._fetch_dicts("SELECT * FROM dbo.vw_verified_emissions WHERE record_id = ?", (record_id,))
        return rows[0]

    # =================================================================
    # FR4: reduction targets
    # =================================================================
    _TARGET_COLUMNS = "target_id, target_name, facility_id, baseline_year, target_year, reduction_pct, created_by"

    def _validate_target(self, target: ReductionTarget) -> None:
        target.target_name = Validator.require_text(target.target_name, "Target name", 100)
        target.baseline_year = Validator.parse_year(target.baseline_year, "Baseline year")
        target.target_year = Validator.parse_year(target.target_year, "Target year")
        if target.baseline_year >= target.target_year:  # BR3
            raise InvalidTargetException(target.baseline_year, target.target_year)
        target.reduction_pct = Validator.parse_percentage(target.reduction_pct, "Reduction %")
        if target.facility_id is not None:
            self.get_facility(target.facility_id)

    def add_reduction_target(self, target: ReductionTarget) -> int:
        user = self._require_user()
        self._validate_target(target)
        target.created_by = user.user_id
        new_id = self._insert_returning_id(
            "INSERT INTO dbo.reduction_target (target_name, facility_id, baseline_year, target_year, "
            "reduction_pct, created_by) OUTPUT INSERTED.target_id VALUES (?, ?, ?, ?, ?, ?)",
            (target.target_name, target.facility_id, target.baseline_year, target.target_year,
             target.reduction_pct, target.created_by),
            duplicate_message=f"A target named '{target.target_name}' already exists.")
        target.target_id = new_id
        self._log("ADD_TARGET", "reduction_target", new_id,
                  {"target_name": target.target_name, "facility_id": target.facility_id,
                   "baseline_year": target.baseline_year, "target_year": target.target_year,
                   "reduction_pct": target.reduction_pct})
        return new_id

    def get_reduction_target(self, target_id: int) -> ReductionTarget:
        row = self._fetch_one(f"SELECT {self._TARGET_COLUMNS} FROM dbo.reduction_target WHERE target_id = ?",
                              (target_id,))
        if row is None:
            raise RecordNotFoundException("Reduction target", target_id)
        return self._to_target(row)

    def list_reduction_targets(self) -> list[ReductionTarget]:
        rows = self._fetch_all(f"SELECT {self._TARGET_COLUMNS} FROM dbo.reduction_target ORDER BY target_id")
        return [self._to_target(r) for r in rows]

    def update_reduction_target(self, target: ReductionTarget) -> None:
        self._require_user()
        self.get_reduction_target(target.target_id)
        self._validate_target(target)
        self._execute(
            "UPDATE dbo.reduction_target SET target_name = ?, facility_id = ?, baseline_year = ?, target_year = ?, "
            "reduction_pct = ? WHERE target_id = ?",
            (target.target_name, target.facility_id, target.baseline_year, target.target_year,
             target.reduction_pct, target.target_id),
            duplicate_message=f"A target named '{target.target_name}' already exists.")
        self._log("UPDATE_TARGET", "reduction_target", target.target_id,
                  {"baseline_year": target.baseline_year, "target_year": target.target_year,
                   "reduction_pct": target.reduction_pct})

    def delete_reduction_target(self, target_id: int) -> None:
        self._require_user()
        target = self.get_reduction_target(target_id)
        self._execute("DELETE FROM dbo.reduction_target WHERE target_id = ?", (target_id,),
                      in_use_message=f"Target '{target.target_name}' has initiatives and cannot be deleted.")
        self._log("DELETE_TARGET", "reduction_target", target_id, {"target_name": target.target_name})

    # =================================================================
    # FR4: initiatives and the initiative <-> facility junction
    # =================================================================
    _INITIATIVE_COLUMNS = ("initiative_id, initiative_name, description, target_id, start_date, end_date, budget, "
                           "initiative_status")

    def _validate_initiative(self, initiative: Initiative) -> None:
        initiative.initiative_name = Validator.require_text(initiative.initiative_name, "Initiative name", 100)
        if initiative.description is not None:
            initiative.description = initiative.description.strip()[:255] or None
        self.get_reduction_target(Validator.parse_int(initiative.target_id, "Target ID", 1))
        initiative.start_date = Validator.parse_date(initiative.start_date, "Start date")
        if initiative.end_date is not None:
            initiative.end_date = Validator.parse_date(initiative.end_date, "End date")
            if initiative.end_date < initiative.start_date:
                raise ValidationException("End date cannot be before the start date.")
        initiative.budget = Validator.parse_decimal(initiative.budget, "Budget", allow_zero=True,
                                                    max_value=Decimal("9999999999999999.99"))
        if initiative.budget != initiative.budget.quantize(Decimal("0.01")):
            raise ValidationException("Budget can have at most 2 decimal places.")
        initiative.initiative_status = Validator.parse_choice(
            initiative.initiative_status, "Initiative status", [s.value for s in InitiativeStatus])

    @staticmethod
    def _validate_link(link: InitiativeFacility) -> None:
        link.facility_id = Validator.parse_int(link.facility_id, "Facility ID", 1)
        link.expected_reduction_pct = Validator.parse_percentage(link.expected_reduction_pct,
                                                                 "Expected reduction %")
        link.assigned_on = Validator.parse_date(link.assigned_on or date.today(), "Assigned on")

    def add_initiative(self, initiative: Initiative, facility_links: list[InitiativeFacility]) -> int:
        """Writes the initiative and its facility links in ONE transaction: commit if all
        inserts succeed, roll back everything if any of them fails."""
        self._require_user()
        self._validate_initiative(initiative)
        if not facility_links:
            raise ValidationException("An initiative needs at least one facility.")
        for link in facility_links:
            self._validate_link(link)
        facility_ids = [link.facility_id for link in facility_links]
        if len(set(facility_ids)) != len(facility_ids):
            raise ValidationException("The same facility is listed twice for this initiative.")

        cursor = self._conn.cursor()
        current_link: InitiativeFacility | None = None
        try:
            cursor.execute(
                "INSERT INTO dbo.initiative (initiative_name, description, target_id, start_date, end_date, budget, "
                "initiative_status) OUTPUT INSERTED.initiative_id VALUES (?, ?, ?, ?, ?, ?, ?)",
                (initiative.initiative_name, initiative.description, initiative.target_id, initiative.start_date,
                 initiative.end_date, initiative.budget, initiative.initiative_status))
            new_id = int(cursor.fetchone()[0])
            for current_link in facility_links:
                current_link.initiative_id = new_id
                cursor.execute(
                    "INSERT INTO dbo.initiative_facility (initiative_id, facility_id, expected_reduction_pct, "
                    "assigned_on) VALUES (?, ?, ?, ?)",
                    (new_id, current_link.facility_id, current_link.expected_reduction_pct,
                     current_link.assigned_on))
            self._conn.commit()
        except pyodbc.Error as ex:
            self._conn.rollback()
            if current_link is not None and "(547)" in str(ex) and "fk_initfac_facility" in str(ex):
                raise RecordNotFoundException("Facility", current_link.facility_id) from ex
            raise self._translate_error(
                ex, f"An initiative named '{initiative.initiative_name}' already exists.", "") from ex
        finally:
            cursor.close()

        initiative.initiative_id = new_id
        self._log("ADD_INITIATIVE", "initiative", new_id,
                  {"initiative_name": initiative.initiative_name, "target_id": initiative.target_id,
                   "budget": initiative.budget,
                   "facilities": [{"facility_id": l.facility_id, "expected_reduction_pct": l.expected_reduction_pct}
                                  for l in facility_links]})
        return new_id

    def get_initiative(self, initiative_id: int) -> Initiative:
        row = self._fetch_one(f"SELECT {self._INITIATIVE_COLUMNS} FROM dbo.initiative WHERE initiative_id = ?",
                              (initiative_id,))
        if row is None:
            raise RecordNotFoundException("Initiative", initiative_id)
        return self._to_initiative(row)

    def list_initiatives(self) -> list[Initiative]:
        rows = self._fetch_all(f"SELECT {self._INITIATIVE_COLUMNS} FROM dbo.initiative ORDER BY initiative_id")
        return [self._to_initiative(r) for r in rows]

    def update_initiative_status(self, initiative_id: int, status: str) -> None:
        self._require_user()
        initiative = self.get_initiative(initiative_id)
        new_status = Validator.parse_choice(status, "Initiative status", [s.value for s in InitiativeStatus])
        self._execute("UPDATE dbo.initiative SET initiative_status = ? WHERE initiative_id = ?",
                      (new_status, initiative_id))
        self._log("UPDATE_INITIATIVE_STATUS", "initiative", initiative_id,
                  {"from_status": initiative.initiative_status, "to_status": new_status})

    def delete_initiative(self, initiative_id: int) -> None:
        self._require_user()
        initiative = self.get_initiative(initiative_id)
        # junction rows are removed by ON DELETE CASCADE in the same statement
        self._execute("DELETE FROM dbo.initiative WHERE initiative_id = ?", (initiative_id,))
        self._log("DELETE_INITIATIVE", "initiative", initiative_id,
                  {"initiative_name": initiative.initiative_name})

    def link_facility_to_initiative(self, link: InitiativeFacility) -> None:
        self._require_user()
        self.get_initiative(Validator.parse_int(link.initiative_id, "Initiative ID", 1))
        self._validate_link(link)
        facility = self.get_facility(link.facility_id)
        self._execute(
            "INSERT INTO dbo.initiative_facility (initiative_id, facility_id, expected_reduction_pct, assigned_on) "
            "VALUES (?, ?, ?, ?)",
            (link.initiative_id, link.facility_id, link.expected_reduction_pct, link.assigned_on),
            duplicate_message=f"Facility {facility.facility_code} is already linked to initiative "
                              f"{link.initiative_id}.")
        self._log("LINK_FACILITY", "initiative", link.initiative_id,
                  {"facility_id": link.facility_id, "facility_code": facility.facility_code,
                   "expected_reduction_pct": link.expected_reduction_pct})

    def unlink_facility_from_initiative(self, initiative_id: int, facility_id: int) -> None:
        self._require_user()
        rows = self._execute("DELETE FROM dbo.initiative_facility WHERE initiative_id = ? AND facility_id = ?",
                             (initiative_id, facility_id))
        if rows == 0:
            raise RecordNotFoundException("Initiative-facility link", f"{initiative_id}/{facility_id}")
        self._log("UNLINK_FACILITY", "initiative", initiative_id, {"facility_id": facility_id})

    def list_initiative_facilities(self, initiative_id: int) -> list[dict]:
        self.get_initiative(initiative_id)
        return self._fetch_dicts(
            "SELECT fi.initiative_id, f.facility_id, f.facility_code, f.facility_name, "
            "fi.expected_reduction_pct, fi.assigned_on "
            "FROM dbo.initiative_facility fi INNER JOIN dbo.facility f ON f.facility_id = fi.facility_id "
            "WHERE fi.initiative_id = ? ORDER BY f.facility_code", (initiative_id,))

    # =================================================================
    # Reports R1-R3 (verified data only - BR2)
    # =================================================================
    def report_emissions_by_facility_quarter(self, year: int | None = None) -> list[dict]:
        sql = ("SELECT facility_code, facility_name, activity_year, activity_quarter, COUNT(*) AS entry_count, "
               "SUM(co2e_kg) AS total_co2e_kg, CAST(SUM(co2e_kg) / 1000 AS DECIMAL(18, 3)) AS total_co2e_tonnes "
               "FROM dbo.vw_verified_emissions ")
        params: tuple = ()
        if year is not None:
            sql += "WHERE activity_year = ? "
            params = (Validator.parse_year(year, "Year"),)
        sql += ("GROUP BY facility_code, facility_name, activity_year, activity_quarter "
                "ORDER BY facility_code, activity_year, activity_quarter")
        return self._fetch_dicts(sql, params)

    def report_target_progress(self) -> list[dict]:
        return self._fetch_dicts(
            "SELECT target_id, target_name, target_scope, baseline_year, target_year, reduction_pct, baseline_kg, "
            "target_kg, current_year, quarters_compared, comparable_baseline_kg, current_kg, achieved_pct, "
            "progress_pct, progress_status FROM dbo.vw_target_progress ORDER BY target_id")

    def report_top_emission_sources(self, limit: int = 5) -> list[dict]:
        limit = Validator.parse_int(limit, "Number of sources", 1, 100)
        return self._fetch_dicts(
            "SELECT TOP (?) facility_code, facility_name, type_code, type_name, ghg_scope, "
            "SUM(quantity) AS total_quantity, unit, SUM(co2e_kg) AS total_co2e_kg, "
            "CAST(SUM(co2e_kg) * 100 / (SELECT SUM(co2e_kg) FROM dbo.vw_verified_emissions) AS DECIMAL(6, 2)) "
            "AS share_pct "
            "FROM dbo.vw_verified_emissions "
            "GROUP BY facility_code, facility_name, type_code, type_name, ghg_scope, unit "
            "ORDER BY total_co2e_kg DESC, facility_code, type_code", (limit,))

    # =================================================================
    # Optional extra: estimated saving of an initiative
    # =================================================================
    def estimate_initiative_saving(self, initiative_id: int) -> dict:
        """For each linked facility: basis = the facility's verified emissions in the baseline year of
        the target the initiative supports; estimated annual saving = basis x expected reduction %."""
        initiative = self.get_initiative(initiative_id)
        rows = self._fetch_dicts(
            "SELECT f.facility_code, f.facility_name, fi.expected_reduction_pct, t.baseline_year AS basis_year, "
            "ISNULL(SUM(v.co2e_kg), 0) AS basis_kg "
            "FROM dbo.initiative_facility fi "
            "INNER JOIN dbo.initiative i       ON i.initiative_id = fi.initiative_id "
            "INNER JOIN dbo.reduction_target t ON t.target_id = i.target_id "
            "INNER JOIN dbo.facility f         ON f.facility_id = fi.facility_id "
            "LEFT JOIN dbo.vw_verified_emissions v ON v.facility_id = fi.facility_id "
            "      AND v.activity_year = t.baseline_year "
            "WHERE fi.initiative_id = ? "
            "GROUP BY f.facility_code, f.facility_name, fi.expected_reduction_pct, t.baseline_year "
            "ORDER BY f.facility_code", (initiative_id,))
        total = Decimal("0.000")
        for row in rows:
            row["saving_kg"] = (row["basis_kg"] * row["expected_reduction_pct"] / 100).quantize(
                CO2E_PRECISION, rounding=ROUND_HALF_UP)
            total += row["saving_kg"]
        cost_per_tonne = None
        if total > 0:
            cost_per_tonne = (initiative.budget / (total / 1000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {"initiative": initiative, "facilities": rows, "total_saving_kg": total,
                "total_saving_tonnes": (total / 1000).quantize(CO2E_PRECISION, rounding=ROUND_HALF_UP),
                "cost_per_tonne": cost_per_tonne}

    # =================================================================
    # MongoDB activity log (delegates to the DAO)
    # =================================================================
    def get_recent_activity_log(self, limit: int = 20) -> list[dict]:
        return self._log_dao.find_recent(Validator.parse_int(limit, "Number of entries", 1, 500))

    def find_activity_log_by_record(self, record_id: int, entity: str | None = None) -> list[dict]:
        return self._log_dao.find_by_record_id(record_id, entity)

    def find_activity_log_by_date_range(self, start: date, end: date) -> list[dict]:
        start = Validator.parse_date(start, "From date")
        end = Validator.parse_date(end, "To date")
        if end < start:
            raise ValidationException("'To date' cannot be before 'From date'.")
        return self._log_dao.find_by_date_range(datetime.combine(start, time.min), datetime.combine(end, time.max))

    def count_activity_log_by_operation(self) -> list[dict]:
        return self._log_dao.count_by_operation()
