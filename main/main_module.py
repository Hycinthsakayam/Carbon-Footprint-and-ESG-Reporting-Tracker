"""MainModule: menu-driven console application for the Carbon Footprint and ESG Reporting Tracker.

Run from the project root:   python -m main.main_module
Every user-defined exception is handled here, so the menu never crashes.
"""
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

if __package__ in (None, ""):  # allow "python main/main_module.py" as well
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dao import ESGTrackerService, ESGTrackerServiceImpl
from entity import (ActivityRecord, ActivityType, EmissionFactor, Facility, Initiative, InitiativeFacility,
                    InitiativeStatus, RecordStatus, ReductionTarget)
from exception import (DatabaseConnectionException, DuplicateRecordException, EmissionFactorNotFoundException,
                       ESGTrackerException, InvalidStatusTransitionException, InvalidTargetException,
                       RecordInUseException, RecordNotFoundException, SelfVerificationException,
                       UnauthorizedActionException, UnverifiedEntryException, ValidationException)
from util import DBConnUtil, MongoConnUtil, Validator


class MainModule:

    def __init__(self, service: ESGTrackerService):
        self._service = service

    # =================================================================
    # entry point
    # =================================================================
    @staticmethod
    def main() -> None:
        print("=" * 64)
        print("   CARBON FOOTPRINT AND ESG REPORTING TRACKER")
        print("=" * 64)
        try:
            service = ESGTrackerServiceImpl()
        except ESGTrackerException as ex:
            print(f"\n[Database] {ex.message}")
            print("Check config.ini and that SQL Server is running, then try again.")
            return
        try:
            MainModule(service).run()
        except (KeyboardInterrupt, EOFError):
            print("\n\nInput closed. Goodbye.")
        finally:
            DBConnUtil.close_connection()
            MongoConnUtil.close_connection()

    def run(self) -> None:
        while self._service.current_user is None:
            self._run_action(self._login)
        while True:
            user = self._service.current_user
            print("\n" + "=" * 64)
            print(f" MAIN MENU            logged in as {user.user_name} ({user.user_role})")
            print("=" * 64)
            print("  1. Facilities and activity types        (FR1)")
            print("  2. Emission factors by year             (FR2)")
            print("  3. Activity data and CO2e               (FR3)")
            print("  4. Verification workflow                (FR5)")
            print("  5. Reduction targets and initiatives    (FR4)")
            print("  6. Reports                              (R1-R3)")
            print("  7. Activity log (MongoDB)")
            print("  8. Switch user")
            print("  0. Exit")
            match self._ask("Choose an option"):
                case "1": self._facility_menu()
                case "2": self._factor_menu()
                case "3": self._activity_menu()
                case "4": self._verification_menu()
                case "5": self._target_menu()
                case "6": self._report_menu()
                case "7": self._log_menu()
                case "8": self._run_action(self._login)
                case "0":
                    print("\nGoodbye.")
                    return
                case _:
                    print("  Please choose one of the listed numbers.")

    # =================================================================
    # exception handling for every menu action
    # =================================================================
    def _run_action(self, action) -> None:
        if hasattr(self._service, "last_log_warning"):
            self._service.last_log_warning = None
        try:
            action()
            warning = getattr(self._service, "last_log_warning", None)
            if warning:
                print(f"  [Warning] Saved, but the activity log was not written: {warning}")
        except RecordNotFoundException as ex:
            print(f"  [Not found] {ex.message}")
        except EmissionFactorNotFoundException as ex:
            print(f"  [BR1] {ex.message}")
        except UnverifiedEntryException as ex:
            print(f"  [BR2] {ex.message}")
        except InvalidTargetException as ex:
            print(f"  [BR3] {ex.message}")
        except SelfVerificationException as ex:
            print(f"  [BR4] {ex.message}")
        except InvalidStatusTransitionException as ex:
            print(f"  [Lifecycle] {ex.message}")
        except UnauthorizedActionException as ex:
            print(f"  [Not allowed] {ex.message}")
        except ValidationException as ex:
            print(f"  [Invalid input] {ex.message}")
        except DuplicateRecordException as ex:
            print(f"  [Duplicate] {ex.message}")
        except RecordInUseException as ex:
            print(f"  [In use] {ex.message}")
        except DatabaseConnectionException as ex:
            print(f"  [Database] {ex.message}")
        except ESGTrackerException as ex:
            print(f"  [Error] {ex.message}")
        except (KeyboardInterrupt, EOFError):
            raise
        except Exception as ex:  # last safety net: the menu must never crash
            print(f"  [Unexpected error] {type(ex).__name__}: {ex}")

    def _submenu(self, title: str, options: dict[str, tuple[str, object]]) -> None:
        while True:
            print(f"\n--- {title} ---")
            for key, (label, _) in options.items():
                print(f"  {key:>2}. {label}")
            print("   0. Back")
            choice = self._ask("Choose an option")
            if choice == "0":
                return
            if choice in options:
                self._run_action(options[choice][1])
            else:
                print("  Please choose one of the listed numbers.")

    # =================================================================
    # input / output helpers
    # =================================================================
    @staticmethod
    def _ask(prompt: str) -> str:
        return input(f"  {prompt}: ").strip()

    def _ask_int(self, prompt: str, min_value: int | None = 1, max_value: int | None = None) -> int:
        return Validator.parse_int(self._ask(prompt), prompt, min_value, max_value)

    def _ask_optional_int(self, prompt: str) -> int | None:
        text = self._ask(prompt + " (blank = none)")
        return None if not text else Validator.parse_int(text, prompt, 1)

    def _ask_keep(self, prompt: str, current: object) -> str:
        """Ask for a new value; blank keeps the current one."""
        text = self._ask(f"{prompt} [{self._fmt(current)}]")
        return text if text else ("" if current is None else str(current))

    @staticmethod
    def _fmt(value: object) -> str:
        if value is None:
            return "-"
        if isinstance(value, bool):
            return "Yes" if value else "No"
        if isinstance(value, Decimal):
            return f"{value:,}"
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M")
        if isinstance(value, date):
            return value.isoformat()
        return str(value)

    @staticmethod
    def _print_table(headers: list[str], rows: list[list]) -> None:
        if not rows:
            print("  (no rows)")
            return
        texts = [[MainModule._fmt(cell) for cell in row] for row in rows]
        widths = [max(len(h), *(len(r[i]) for r in texts)) for i, h in enumerate(headers)]
        line = "  " + "-+-".join("-" * w for w in widths)
        print("  " + " | ".join(h.ljust(w) for h, w in zip(headers, widths)))
        print(line)
        for row, raw in zip(texts, rows):
            cells = [c.rjust(w) if isinstance(v, (int, Decimal)) and not isinstance(v, bool) else c.ljust(w)
                     for c, w, v in zip(row, widths, raw)]
            print("  " + " | ".join(cells))
        print(f"  ({len(rows)} row{'s' if len(rows) != 1 else ''})")

    def _lookups(self) -> tuple[dict[int, str], dict[int, ActivityType], dict[int, str]]:
        facilities = {f.facility_id: f.facility_code for f in self._service.list_facilities()}
        types = {t.activity_type_id: t for t in self._service.list_activity_types()}
        users = {u.user_id: u.user_name for u in self._service.list_users()}
        return facilities, types, users

    # =================================================================
    # login
    # =================================================================
    def _login(self) -> None:
        users = self._service.list_users()
        print("\nUsers:")
        self._print_table(["#", "User name", "Full name", "Role"],
                          [[u.user_id, u.user_name, u.full_name, u.user_role] for u in users])
        text = self._ask("Log in as (user name or #)")
        if text.isdigit():
            match = next((u for u in users if u.user_id == int(text)), None)
            if match is None:
                raise RecordNotFoundException("User", text, "number")
            text = match.user_name
        user = self._service.login(text)
        print(f"  Welcome, {user.full_name} ({user.user_role}).")

    # =================================================================
    # FR1: facilities and activity types
    # =================================================================
    def _facility_menu(self) -> None:
        self._submenu("Facilities and activity types (FR1)", {
            "1": ("List facilities", self._list_facilities),
            "2": ("Add facility", self._add_facility),
            "3": ("Update facility", self._update_facility),
            "4": ("Delete facility", self._delete_facility),
            "5": ("List activity types", self._list_activity_types),
            "6": ("Add activity type", self._add_activity_type),
            "7": ("Update activity type", self._update_activity_type),
            "8": ("Delete activity type", self._delete_activity_type),
        })

    def _list_facilities(self) -> None:
        self._print_table(["ID", "Code", "Name", "Type", "City", "Country", "Active"],
                          [[f.facility_id, f.facility_code, f.facility_name, f.facility_type, f.city, f.country,
                            f.is_active] for f in self._service.list_facilities()])

    def _add_facility(self) -> None:
        facility = Facility(None, self._ask("Facility code (e.g. DEL-OFF)"), self._ask("Facility name"),
                            self._ask("Facility type (Office, Plant, ...)"), self._ask("City"), self._ask("Country"))
        new_id = self._service.add_facility(facility)
        print(f"  Facility {facility.facility_code} saved with ID {new_id}.")

    def _update_facility(self) -> None:
        facility = self._service.get_facility(self._ask_int("Facility ID"))
        print("  Press Enter to keep the value in brackets.")
        facility.facility_code = self._ask_keep("Facility code", facility.facility_code)
        facility.facility_name = self._ask_keep("Facility name", facility.facility_name)
        facility.facility_type = self._ask_keep("Facility type", facility.facility_type)
        facility.city = self._ask_keep("City", facility.city)
        facility.country = self._ask_keep("Country", facility.country)
        active = self._ask_keep("Active (Y/N)", "Y" if facility.is_active else "N")
        facility.is_active = Validator.parse_choice(active, "Active", ["Y", "N"]) == "Y"
        self._service.update_facility(facility)
        print("  Facility updated.")

    def _delete_facility(self) -> None:
        facility_id = self._ask_int("Facility ID")
        self._service.delete_facility(facility_id)
        print("  Facility deleted.")

    def _list_activity_types(self) -> None:
        self._print_table(["ID", "Code", "Name", "Unit", "Scope"],
                          [[t.activity_type_id, t.type_code, t.type_name, t.unit, t.ghg_scope]
                           for t in self._service.list_activity_types()])

    def _add_activity_type(self) -> None:
        activity_type = ActivityType(None, self._ask("Type code (e.g. PETROL)"), self._ask("Type name"),
                                     self._ask("Unit (kWh, litre, kg, ...)"),
                                     self._ask_int("GHG scope (1, 2 or 3)", 1, 3))
        new_id = self._service.add_activity_type(activity_type)
        print(f"  Activity type {activity_type.type_code} saved with ID {new_id}.")

    def _update_activity_type(self) -> None:
        activity_type = self._service.get_activity_type(self._ask_int("Activity type ID"))
        print("  Press Enter to keep the value in brackets.")
        activity_type.type_code = self._ask_keep("Type code", activity_type.type_code)
        activity_type.type_name = self._ask_keep("Type name", activity_type.type_name)
        activity_type.unit = self._ask_keep("Unit", activity_type.unit)
        activity_type.ghg_scope = self._ask_keep("GHG scope", activity_type.ghg_scope)
        self._service.update_activity_type(activity_type)
        print("  Activity type updated.")

    def _delete_activity_type(self) -> None:
        self._service.delete_activity_type(self._ask_int("Activity type ID"))
        print("  Activity type deleted.")

    # =================================================================
    # FR2: emission factors
    # =================================================================
    def _factor_menu(self) -> None:
        self._submenu("Emission factors by year (FR2)", {
            "1": ("List all factors", lambda: self._list_factors(None)),
            "2": ("List factors for one year", lambda: self._list_factors(
                Validator.parse_year(self._ask("Year"), "Year"))),
            "3": ("Add factor", self._add_factor),
            "4": ("Update factor value / source", self._update_factor),
            "5": ("Delete factor", self._delete_factor),
            "6": ("Find factor for activity type and year", self._find_factor),
        })

    def _list_factors(self, year: int | None) -> None:
        _, types, _ = self._lookups()
        self._print_table(["ID", "Type", "Year", "kg CO2e / unit", "Unit", "Source"],
                          [[f.factor_id, types[f.activity_type_id].type_code, f.factor_year, f.kg_co2e_per_unit,
                            types[f.activity_type_id].unit, f.source]
                           for f in self._service.list_emission_factors(year)])

    def _add_factor(self) -> None:
        self._list_activity_types()
        factor = EmissionFactor(None, self._ask_int("Activity type ID"),
                                Validator.parse_year(self._ask("Year"), "Year"),
                                Validator.parse_decimal(self._ask("kg CO2e per unit"), "kg CO2e per unit"),
                                self._ask("Source"))
        new_id = self._service.add_emission_factor(factor)
        print(f"  Factor saved with ID {new_id}.")

    def _update_factor(self) -> None:
        factor = self._service.get_emission_factor(self._ask_int("Factor ID"))
        print("  Press Enter to keep the value in brackets. Records already calculated keep their CO2e.")
        factor.kg_co2e_per_unit = Validator.parse_decimal(
            self._ask_keep("kg CO2e per unit", factor.kg_co2e_per_unit), "kg CO2e per unit")
        factor.source = self._ask_keep("Source", factor.source)
        self._service.update_emission_factor(factor)
        print("  Factor updated.")

    def _delete_factor(self) -> None:
        self._service.delete_emission_factor(self._ask_int("Factor ID"))
        print("  Factor deleted.")

    def _find_factor(self) -> None:
        factor = self._service.get_factor_for_year(self._ask_int("Activity type ID"),
                                                   Validator.parse_year(self._ask("Year"), "Year"))
        print(f"  Factor {factor.factor_id}: {factor.kg_co2e_per_unit} kg CO2e per unit "
              f"({factor.factor_year}, {factor.source})")

    # =================================================================
    # FR3: activity data and CO2e
    # =================================================================
    def _activity_menu(self) -> None:
        self._submenu("Activity data and CO2e (FR3)", {
            "1": ("Log new activity (saved as Draft)", self._log_activity),
            "2": ("List all activity records", lambda: self._list_records(None)),
            "3": ("List records by status", lambda: self._list_records(
                Validator.parse_choice(self._ask("Status (Draft/Submitted/Verified)"), "Status",
                                       [s.value for s in RecordStatus]))),
            "4": ("View one record", self._view_record),
            "5": ("Edit a Draft record (recalculates CO2e)", self._update_record),
            "6": ("Delete a Draft record", self._delete_record),
            "7": ("Preview a CO2e calculation (not saved)", self._preview_calculation),
        })

    def _ask_record_inputs(self, record: ActivityRecord, editing: bool) -> None:
        if editing:
            print("  Press Enter to keep the value in brackets.")
            record.facility_id = Validator.parse_int(self._ask_keep("Facility ID", record.facility_id),
                                                     "Facility ID", 1)
            record.activity_type_id = Validator.parse_int(
                self._ask_keep("Activity type ID", record.activity_type_id), "Activity type ID", 1)
            record.activity_date = Validator.parse_date(
                self._ask_keep("Activity date (YYYY-MM-DD)", record.activity_date), "Activity date")
            record.quantity = Validator.parse_decimal(self._ask_keep("Quantity", record.quantity), "Quantity")
            record.notes = self._ask_keep("Notes", record.notes) or None
        else:
            self._list_facilities()
            record.facility_id = self._ask_int("Facility ID")
            self._list_activity_types()
            record.activity_type_id = self._ask_int("Activity type ID")
            record.activity_date = Validator.parse_date(self._ask("Activity date (YYYY-MM-DD)"), "Activity date")
            record.quantity = Validator.parse_decimal(self._ask("Quantity"), "Quantity")
            record.notes = self._ask("Notes (optional)") or None

    def _print_record(self, record: ActivityRecord) -> None:
        facilities, types, users = self._lookups()
        activity_type = types.get(record.activity_type_id)
        factor = self._service.get_emission_factor(record.factor_id)
        print(f"  Record {record.record_id}: {facilities.get(record.facility_id)} / "
              f"{activity_type.type_code} on {record.activity_date}")
        print(f"    {record.quantity:,} {activity_type.unit} x {factor.kg_co2e_per_unit} kg CO2e/{activity_type.unit} "
              f"({factor.factor_year} factor) = {record.co2e_kg:,} kg CO2e")
        print(f"    Status: {record.record_status} | entered by {users.get(record.entered_by)} "
              f"at {self._fmt(record.entered_at)} | verified by {users.get(record.verified_by, '-')} "
              f"at {self._fmt(record.verified_at)}")
        if record.notes:
            print(f"    Notes: {record.notes}")

    def _log_activity(self) -> None:
        record = ActivityRecord()
        self._ask_record_inputs(record, editing=False)
        saved = self._service.log_activity(record)
        print("  Activity logged as Draft:")
        self._print_record(saved)

    def _list_records(self, status: str | None) -> None:
        facilities, types, users = self._lookups()
        self._print_table(
            ["ID", "Facility", "Type", "Date", "Quantity", "Unit", "CO2e kg", "Status", "Entered by", "Verified by"],
            [[r.record_id, facilities.get(r.facility_id), types[r.activity_type_id].type_code, r.activity_date,
              r.quantity, types[r.activity_type_id].unit, r.co2e_kg, r.record_status, users.get(r.entered_by),
              users.get(r.verified_by)] for r in self._service.list_activity_records(status)])

    def _view_record(self) -> None:
        self._print_record(self._service.get_activity_record(self._ask_int("Record ID")))

    def _update_record(self) -> None:
        record = self._service.get_activity_record(self._ask_int("Record ID"))
        if record.record_status != RecordStatus.DRAFT:
            raise InvalidStatusTransitionException(record.record_id, record.record_status, "edit")
        self._ask_record_inputs(record, editing=True)
        saved = self._service.update_activity_record(record)
        print("  Record updated:")
        self._print_record(saved)

    def _delete_record(self) -> None:
        self._service.delete_activity_record(self._ask_int("Record ID"))
        print("  Record deleted.")

    def _preview_calculation(self) -> None:
        activity_type_id = self._ask_int("Activity type ID")
        year = Validator.parse_year(self._ask("Year of the activity"), "Year")
        quantity = Validator.parse_decimal(self._ask("Quantity"), "Quantity")
        factor = self._service.get_factor_for_year(activity_type_id, year)
        co2e = self._service.calculate_co2e(quantity, factor.kg_co2e_per_unit)
        print(f"  {quantity:,} x {factor.kg_co2e_per_unit} ({year} factor) = {co2e:,} kg CO2e "
              f"({co2e / 1000:,.3f} t)")

    # =================================================================
    # FR5: verification workflow
    # =================================================================
    def _verification_menu(self) -> None:
        self._submenu("Verification workflow (FR5)  Draft -> Submitted -> Verified", {
            "1": ("List Draft records", lambda: self._list_records(RecordStatus.DRAFT)),
            "2": ("Submit a Draft record for verification", self._submit_record),
            "3": ("List records waiting for verification", lambda: self._list_records(RecordStatus.SUBMITTED)),
            "4": ("Verify a submitted record (VERIFIER only)", self._verify_record),
            "5": ("Return a submitted record to Draft (VERIFIER only)", self._return_record),
            "6": ("View a verified entry as reported (BR2)", self._view_verified),
        })

    def _submit_record(self) -> None:
        record = self._service.submit_activity_record(self._ask_int("Record ID"))
        print(f"  Record {record.record_id} is now {record.record_status}.")

    def _verify_record(self) -> None:
        record = self._service.verify_activity_record(self._ask_int("Record ID"))
        print(f"  Record {record.record_id} is now {record.record_status} and will appear in reports.")

    def _return_record(self) -> None:
        record = self._service.return_activity_record_to_draft(self._ask_int("Record ID"))
        print(f"  Record {record.record_id} returned to {record.record_status}.")

    def _view_verified(self) -> None:
        row = self._service.get_verified_record(self._ask_int("Record ID"))
        for key, value in row.items():
            print(f"    {key:<18} {self._fmt(value)}")

    # =================================================================
    # FR4: targets and initiatives
    # =================================================================
    def _target_menu(self) -> None:
        self._submenu("Reduction targets and initiatives (FR4)", {
            "1": ("List targets", self._list_targets),
            "2": ("Add target", self._add_target),
            "3": ("Update target", self._update_target),
            "4": ("Delete target", self._delete_target),
            "5": ("List initiatives", self._list_initiatives),
            "6": ("Add initiative with facilities (one transaction)", self._add_initiative),
            "7": ("Show facilities of an initiative", self._show_initiative_facilities),
            "8": ("Link a facility to an initiative", self._link_facility),
            "9": ("Unlink a facility from an initiative", self._unlink_facility),
            "10": ("Change initiative status", self._change_initiative_status),
            "11": ("Delete initiative", self._delete_initiative),
            "12": ("Track progress against targets (R2)", self._report_r2),
            "13": ("Estimate saving of an initiative (optional extra)", self._estimate_saving),
        })

    def _list_targets(self) -> None:
        facilities, _, users = self._lookups()
        self._print_table(["ID", "Name", "Facility", "Baseline", "Target year", "Reduction %", "Created by"],
                          [[t.target_id, t.target_name, facilities.get(t.facility_id, "ALL"), t.baseline_year,
                            t.target_year, t.reduction_pct, users.get(t.created_by)]
                           for t in self._service.list_reduction_targets()])

    def _add_target(self) -> None:
        target = ReductionTarget(None, self._ask("Target name"),
                                 self._ask_optional_int("Facility ID (company-wide target)"),
                                 Validator.parse_year(self._ask("Baseline year"), "Baseline year"),
                                 Validator.parse_year(self._ask("Target year"), "Target year"),
                                 Validator.parse_percentage(self._ask("Reduction % (e.g. 20)"), "Reduction %"))
        new_id = self._service.add_reduction_target(target)
        print(f"  Target saved with ID {new_id}.")

    def _update_target(self) -> None:
        target = self._service.get_reduction_target(self._ask_int("Target ID"))
        print("  Press Enter to keep the value in brackets ('-' = company-wide for facility).")
        target.target_name = self._ask_keep("Target name", target.target_name)
        facility_text = self._ask_keep("Facility ID", target.facility_id)
        target.facility_id = None if facility_text in ("", "-") else Validator.parse_int(facility_text,
                                                                                          "Facility ID", 1)
        target.baseline_year = self._ask_keep("Baseline year", target.baseline_year)
        target.target_year = self._ask_keep("Target year", target.target_year)
        target.reduction_pct = self._ask_keep("Reduction %", target.reduction_pct)
        self._service.update_reduction_target(target)
        print("  Target updated.")

    def _delete_target(self) -> None:
        self._service.delete_reduction_target(self._ask_int("Target ID"))
        print("  Target deleted.")

    def _list_initiatives(self) -> None:
        self._print_table(["ID", "Name", "Target", "Start", "End", "Budget", "Status"],
                          [[i.initiative_id, i.initiative_name, i.target_id, i.start_date, i.end_date, i.budget,
                            i.initiative_status] for i in self._service.list_initiatives()])

    def _add_initiative(self) -> None:
        self._list_targets()
        initiative = Initiative(
            None, self._ask("Initiative name"), self._ask("Description (optional)") or None,
            self._ask_int("Target ID"),
            Validator.parse_date(self._ask("Start date (YYYY-MM-DD)"), "Start date"),
            None, Decimal("0"), InitiativeStatus.PLANNED)
        end_text = self._ask("End date (YYYY-MM-DD, blank = open)")
        initiative.end_date = Validator.parse_date(end_text, "End date") if end_text else None
        initiative.budget = Validator.parse_decimal(self._ask("Budget"), "Budget", allow_zero=True)
        initiative.initiative_status = Validator.parse_choice(
            self._ask("Status (Planned/InProgress/Completed/Cancelled)") or "Planned", "Status",
            [s.value for s in InitiativeStatus])
        self._list_facilities()
        links: list[InitiativeFacility] = []
        while True:
            text = self._ask("Facility ID to link (blank to finish)")
            if not text:
                break
            facility_id = Validator.parse_int(text, "Facility ID", 1)
            pct = Validator.parse_percentage(self._ask("  Expected reduction % at this facility"),
                                             "Expected reduction %")
            links.append(InitiativeFacility(None, facility_id, pct, date.today()))
        new_id = self._service.add_initiative(initiative, links)
        print(f"  Initiative saved with ID {new_id} and {len(links)} facility link(s) (committed together).")

    def _show_initiative_facilities(self) -> None:
        rows = self._service.list_initiative_facilities(self._ask_int("Initiative ID"))
        self._print_table(["Facility ID", "Code", "Name", "Expected reduction %", "Assigned on"],
                          [[r["facility_id"], r["facility_code"], r["facility_name"], r["expected_reduction_pct"],
                            r["assigned_on"]] for r in rows])

    def _link_facility(self) -> None:
        link = InitiativeFacility(self._ask_int("Initiative ID"), self._ask_int("Facility ID"),
                                  Validator.parse_percentage(self._ask("Expected reduction %"),
                                                             "Expected reduction %"), date.today())
        self._service.link_facility_to_initiative(link)
        print("  Facility linked.")

    def _unlink_facility(self) -> None:
        self._service.unlink_facility_from_initiative(self._ask_int("Initiative ID"), self._ask_int("Facility ID"))
        print("  Facility unlinked.")

    def _change_initiative_status(self) -> None:
        initiative_id = self._ask_int("Initiative ID")
        self._service.update_initiative_status(
            initiative_id, self._ask("New status (Planned/InProgress/Completed/Cancelled)"))
        print("  Status updated.")

    def _delete_initiative(self) -> None:
        self._service.delete_initiative(self._ask_int("Initiative ID"))
        print("  Initiative and its facility links deleted.")

    def _estimate_saving(self) -> None:
        result = self._service.estimate_initiative_saving(self._ask_int("Initiative ID"))
        initiative = result["initiative"]
        print(f"  {initiative.initiative_name} (budget {initiative.budget:,})")
        self._print_table(["Facility", "Basis year", "Basis kg CO2e", "Expected %", "Estimated saving kg"],
                          [[r["facility_code"], r["basis_year"], r["basis_kg"], r["expected_reduction_pct"],
                            r["saving_kg"]] for r in result["facilities"]])
        print(f"  Estimated saving: {result['total_saving_kg']:,} kg CO2e per year "
              f"({result['total_saving_tonnes']:,} t)")
        if result["cost_per_tonne"] is not None:
            print(f"  Budget per tonne saved (one year): {result['cost_per_tonne']:,}")

    # =================================================================
    # Reports R1-R3
    # =================================================================
    def _report_menu(self) -> None:
        self._submenu("Reports (verified entries only)", {
            "1": ("R1 Emissions per facility per quarter", self._report_r1),
            "2": ("R2 Progress against each target", self._report_r2),
            "3": ("R3 Five biggest emission sources", self._report_r3),
        })

    def _report_r1(self) -> None:
        text = self._ask("Year (blank = all years)")
        year = Validator.parse_year(text, "Year") if text else None
        rows = self._service.report_emissions_by_facility_quarter(year)
        print("\n  R1 - Emissions per facility per quarter (verified entries)")
        self._print_table(["Facility", "Name", "Year", "Qtr", "Entries", "CO2e kg", "CO2e t"],
                          [[r["facility_code"], r["facility_name"], r["activity_year"], f"Q{r['activity_quarter']}",
                            r["entry_count"], r["total_co2e_kg"], r["total_co2e_tonnes"]] for r in rows])

    def _report_r2(self) -> None:
        rows = self._service.report_target_progress()
        print("\n  R2 - Progress against each target (like-for-like quarters, verified entries)")
        self._print_table(["ID", "Target", "Scope", "Base yr", "Target yr", "Goal %", "Baseline kg",
                           "Current yr", "Qtrs", "Comparable base kg", "Current kg", "Achieved %",
                           "Progress %", "Status"],
                          [[r["target_id"], r["target_name"], r["target_scope"], r["baseline_year"],
                            r["target_year"], r["reduction_pct"], r["baseline_kg"], r["current_year"],
                            r["quarters_compared"], r["comparable_baseline_kg"], r["current_kg"],
                            r["achieved_pct"], r["progress_pct"], r["progress_status"]] for r in rows])

    def _report_r3(self) -> None:
        rows = self._service.report_top_emission_sources(5)
        print("\n  R3 - Five biggest emission sources (facility + activity type, verified entries)")
        self._print_table(["#", "Facility", "Activity", "Scope", "Quantity", "Unit", "CO2e kg", "Share %"],
                          [[i, r["facility_code"], r["type_code"], r["ghg_scope"], r["total_quantity"], r["unit"],
                            r["total_co2e_kg"], r["share_pct"]] for i, r in enumerate(rows, start=1)])

    # =================================================================
    # MongoDB activity log
    # =================================================================
    def _log_menu(self) -> None:
        self._submenu("Activity log (MongoDB)", {
            "1": ("Show recent activity log", self._show_recent_log),
            "2": ("Find log entries by record ID", self._find_log_by_record),
            "3": ("Find log entries by date range", self._find_log_by_dates),
            "4": ("Count log entries per operation type", self._count_log),
        })

    def _print_log(self, documents: list[dict]) -> None:
        self._print_table(["When", "Operation", "Entity", "Record ID", "By", "Details"],
                          [[d.get("performed_at"), d.get("operation"), d.get("entity"), d.get("record_id"),
                            d.get("performed_by"),
                            ", ".join(f"{k}={v}" for k, v in (d.get("details") or {}).items())[:70]]
                           for d in documents])

    def _show_recent_log(self) -> None:
        text = self._ask("How many entries (blank = 20)")
        self._print_log(self._service.get_recent_activity_log(Validator.parse_int(text, "Entries", 1, 500)
                                                              if text else 20))

    def _find_log_by_record(self) -> None:
        record_id = self._ask_int("Record ID")
        entity = self._ask("Entity (activity_record, facility, ..., blank = any)") or None
        self._print_log(self._service.find_activity_log_by_record(record_id, entity))

    def _find_log_by_dates(self) -> None:
        start = Validator.parse_date(self._ask("From date (YYYY-MM-DD)"), "From date")
        end = Validator.parse_date(self._ask("To date (YYYY-MM-DD)"), "To date")
        self._print_log(self._service.find_activity_log_by_date_range(start, end))

    def _count_log(self) -> None:
        rows = self._service.count_activity_log_by_operation()
        self._print_table(["Operation", "Count"], [[r["operation"], r["count"]] for r in rows])


if __name__ == "__main__":
    MainModule.main()
