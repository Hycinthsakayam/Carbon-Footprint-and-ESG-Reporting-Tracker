"""Service contract (abstract base class) for every functional requirement FR1-FR5,
the reports R1-R3, the optional saving estimate and the MongoDB activity log."""
from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal

from entity import (ActivityRecord, ActivityType, AppUser, EmissionFactor, Facility, Initiative,
                    InitiativeFacility, ReductionTarget)


class ESGTrackerService(ABC):

    # ---------- users / session ----------
    @abstractmethod
    def login(self, user_name: str) -> AppUser: ...

    @property
    @abstractmethod
    def current_user(self) -> AppUser | None: ...

    @abstractmethod
    def list_users(self) -> list[AppUser]: ...

    # ---------- FR1: facilities ----------
    @abstractmethod
    def add_facility(self, facility: Facility) -> int: ...

    @abstractmethod
    def get_facility(self, facility_id: int) -> Facility: ...

    @abstractmethod
    def list_facilities(self) -> list[Facility]: ...

    @abstractmethod
    def update_facility(self, facility: Facility) -> None: ...

    @abstractmethod
    def delete_facility(self, facility_id: int) -> None: ...

    # ---------- FR1: activity types ----------
    @abstractmethod
    def add_activity_type(self, activity_type: ActivityType) -> int: ...

    @abstractmethod
    def get_activity_type(self, activity_type_id: int) -> ActivityType: ...

    @abstractmethod
    def list_activity_types(self) -> list[ActivityType]: ...

    @abstractmethod
    def update_activity_type(self, activity_type: ActivityType) -> None: ...

    @abstractmethod
    def delete_activity_type(self, activity_type_id: int) -> None: ...

    # ---------- FR2: emission factors by year ----------
    @abstractmethod
    def add_emission_factor(self, factor: EmissionFactor) -> int: ...

    @abstractmethod
    def get_emission_factor(self, factor_id: int) -> EmissionFactor: ...

    @abstractmethod
    def get_factor_for_year(self, activity_type_id: int, year: int) -> EmissionFactor: ...

    @abstractmethod
    def list_emission_factors(self, year: int | None = None) -> list[EmissionFactor]: ...

    @abstractmethod
    def update_emission_factor(self, factor: EmissionFactor) -> None: ...

    @abstractmethod
    def delete_emission_factor(self, factor_id: int) -> None: ...

    # ---------- FR3: activity data and CO2e ----------
    @staticmethod
    @abstractmethod
    def calculate_co2e(quantity: Decimal, kg_co2e_per_unit: Decimal) -> Decimal: ...

    @abstractmethod
    def log_activity(self, record: ActivityRecord) -> ActivityRecord: ...

    @abstractmethod
    def get_activity_record(self, record_id: int) -> ActivityRecord: ...

    @abstractmethod
    def list_activity_records(self, status: str | None = None) -> list[ActivityRecord]: ...

    @abstractmethod
    def update_activity_record(self, record: ActivityRecord) -> ActivityRecord: ...

    @abstractmethod
    def delete_activity_record(self, record_id: int) -> None: ...

    # ---------- FR5: lifecycle and verification ----------
    @abstractmethod
    def submit_activity_record(self, record_id: int) -> ActivityRecord: ...

    @abstractmethod
    def verify_activity_record(self, record_id: int) -> ActivityRecord: ...

    @abstractmethod
    def return_activity_record_to_draft(self, record_id: int) -> ActivityRecord: ...

    @abstractmethod
    def get_verified_record(self, record_id: int) -> dict: ...

    # ---------- FR4: targets ----------
    @abstractmethod
    def add_reduction_target(self, target: ReductionTarget) -> int: ...

    @abstractmethod
    def get_reduction_target(self, target_id: int) -> ReductionTarget: ...

    @abstractmethod
    def list_reduction_targets(self) -> list[ReductionTarget]: ...

    @abstractmethod
    def update_reduction_target(self, target: ReductionTarget) -> None: ...

    @abstractmethod
    def delete_reduction_target(self, target_id: int) -> None: ...

    # ---------- FR4: initiatives (many-to-many with facilities) ----------
    @abstractmethod
    def add_initiative(self, initiative: Initiative, facility_links: list[InitiativeFacility]) -> int: ...

    @abstractmethod
    def get_initiative(self, initiative_id: int) -> Initiative: ...

    @abstractmethod
    def list_initiatives(self) -> list[Initiative]: ...

    @abstractmethod
    def update_initiative_status(self, initiative_id: int, status: str) -> None: ...

    @abstractmethod
    def delete_initiative(self, initiative_id: int) -> None: ...

    @abstractmethod
    def link_facility_to_initiative(self, link: InitiativeFacility) -> None: ...

    @abstractmethod
    def unlink_facility_from_initiative(self, initiative_id: int, facility_id: int) -> None: ...

    @abstractmethod
    def list_initiative_facilities(self, initiative_id: int) -> list[dict]: ...

    # ---------- reports (verified data only - BR2) ----------
    @abstractmethod
    def report_emissions_by_facility_quarter(self, year: int | None = None) -> list[dict]: ...

    @abstractmethod
    def report_target_progress(self) -> list[dict]: ...

    @abstractmethod
    def report_top_emission_sources(self, limit: int = 5) -> list[dict]: ...

    # ---------- optional extra ----------
    @abstractmethod
    def estimate_initiative_saving(self, initiative_id: int) -> dict: ...

    # ---------- MongoDB activity log ----------
    @abstractmethod
    def get_recent_activity_log(self, limit: int = 20) -> list[dict]: ...

    @abstractmethod
    def find_activity_log_by_record(self, record_id: int, entity: str | None = None) -> list[dict]: ...

    @abstractmethod
    def find_activity_log_by_date_range(self, start: date, end: date) -> list[dict]: ...

    @abstractmethod
    def count_activity_log_by_operation(self) -> list[dict]: ...
