# Carbon Footprint and ESG Reporting Tracker

Final capstone project, **Python track**: a console application backed by **Microsoft SQL Server**, with an activity log in **MongoDB**.

A company records activity data for its facilities, such as electricity and fuel use. The application converts that data to CO2e using the emission factor for the year of the activity. It also sets reduction targets and initiatives and tracks progress. Reports include **verified** entries only, and only someone other than the person who entered a record can verify it.

---

## 1. Technology

| Item | Used |
|---|---|
| Language | Python 3.13 |
| Relational database | Microsoft SQL Server (Express), T-SQL scripts |
| Activity log | MongoDB 7+ (tested with 9.0) |
| Drivers | `pyodbc` (ODBC Driver 18 for SQL Server), `pymongo` |
| Settings file | `config.ini` (SQL Server host/port/database/user/password and MongoDB URI/database) |
| Service contract | abstract base class (`abc.ABC`) |
| Money and quantities | `decimal.Decimal` (never `float`) |
| Unit tests | `pytest` |
| Naming | `snake_case` methods, `PascalCase` classes |

## 2. Project structure

```
Carbon Footprint and ESG Reporting Tracker/
├── config.ini                     settings (credentials live only here)
├── requirements.txt
├── sql/
│   ├── 00_create_database.sql     creates CarbonESGDB
│   ├── 01_create_tables.sql       8 tables, keys, constraints, indexes, 2 views
│   ├── 02_sample_data.sql         sample data (5+ rows per master table, 32 activity records)
│   ├── 03_report_queries.sql      R1, R2, R3 (+ BR2 check query)
│   └── 04_transaction_demo.sql    multi-table transaction: COMMIT and ROLLBACK
├── entity/                        entity classes: _attributes, __init__ defaults, @property get/set
├── dao/
│   ├── esg_tracker_service.py         service contract (ABC)
│   ├── esg_tracker_service_impl.py    SQL Server implementation + business rules
│   └── activity_log_dao.py            MongoDB activity log (own class, called by the service)
├── exception/esg_exceptions.py    base exception + 11 specific exceptions
├── util/
│   ├── property_util.py           property reader -> connection string / Mongo settings
│   ├── db_conn_util.py            static SQL Server connection
│   ├── mongo_conn_util.py         returns the MongoDB database object
│   └── validator.py               input validation helpers
├── main/main_module.py            MainModule: menu-driven console app
├── tests/                         pytest suite (51 tests) + test_config.ini
└── docs/
    ├── er_diagram.md                  ER diagram (Mermaid), relationships, 3NF notes
    ├── test_report.txt                last full test run
    ├── demo_A1_A2_transcript.txt      console run of demo scenarios A1 and A2
    └── invalid_input_transcript.txt   console run showing the menu never crashes
```

Every package folder has an `__init__.py`. Entity classes contain no business logic: all rules are in `dao/esg_tracker_service_impl.py`.

## 3. Setup

### 3.1 Prerequisites

- Python 3.13
- SQL Server (Express is fine) and **ODBC Driver 18 for SQL Server** (17 also works: change `driver` in `config.ini`)
- MongoDB running on `mongodb://localhost:27017`
- SQL Server Management Studio (SSMS), or `sqlcmd`

### 3.2 Install the Python packages

```powershell
pip install -r requirements.txt
```

### 3.3 Create the database

**In SSMS:** connect to `localhost\SQLEXPRESS`, then open and **Execute** these scripts in order:

1. `sql/00_create_database.sql`
2. `sql/01_create_tables.sql`
3. `sql/02_sample_data.sql`
4. *(optional)* `sql/03_report_queries.sql`: runs R1 to R3
5. *(optional)* `sql/04_transaction_demo.sql`: shows commit and rollback

**Or with sqlcmd:**

```powershell
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\00_create_database.sql
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\01_create_tables.sql
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\02_sample_data.sql
```

Running `01` and `02` again at any time resets the data to the sample state.

### 3.4 Settings (`config.ini`)

```ini
[sqlserver]
driver = ODBC Driver 18 for SQL Server
host = localhost\SQLEXPRESS
port =                      ; e.g. 1433 for a default instance; empty for a named instance
database = CarbonESGDB
trusted_connection = yes    ; Windows login. Set to "no" and fill username/password for SQL login
username =
password =

[mongodb]
uri = mongodb://localhost:27017
database = carbon_esg_log
collection = activity_log
```

The MongoDB collection is created automatically on first use.

## 4. Run the application

From the project root:

```powershell
python -m main.main_module
```

Log in as one of the sample users (type the number or the user name):

| # | User | Role |
|---|---|---|
| 1 | clerk.anita | DATA_ENTRY_CLERK |
| 2 | clerk.rahul | DATA_ENTRY_CLERK |
| 3 | analyst.priya | SUSTAINABILITY_ANALYST |
| 4 | verifier.james | VERIFIER |
| 5 | verifier.meera | VERIFIER |

### Menu map

| Main menu | What it covers |
|---|---|
| 1. Facilities and activity types | **FR1**: list / add / update / delete facilities and activity types |
| 2. Emission factors by year | **FR2**: list (all or one year) / add / update / delete; find the factor for a type and year |
| 3. Activity data and CO2e | **FR3**: log activity (Draft, CO2e calculated), list, view, edit Draft (recalculated), delete Draft, preview a calculation |
| 4. Verification workflow | **FR5**: submit Draft, list waiting records, verify (VERIFIER), return to Draft, view a verified entry |
| 5. Targets and initiatives | **FR4**: targets CRUD, initiatives with facilities (one transaction), link and unlink facilities, status, delete, **progress (R2)**, **saving estimate** (optional extra) |
| 6. Reports | **R1** emissions per facility per quarter (optional year filter), **R2** progress against targets, **R3** five biggest sources |
| 7. Activity log (MongoDB) | recent entries, find by record ID, find by date range, count per operation (aggregation) |
| 8. Switch user | log in as someone else (needed for BR4 / demo A2) |
| 0. Exit | |

## 5. Run the tests

```powershell
python -m pytest -v
```

The tests use `tests/test_config.ini`, which points to a **separate** SQL Server database (`CarbonESGDB_Test`, created automatically) and a separate MongoDB database (`carbon_esg_log_test`). Before **every** test, the schema and sample data are rebuilt from the same `sql/01` and `sql/02` scripts and the log collection is emptied. Tests therefore run in any order and never touch your demo data.

**Result: 51 passed** (see `docs/test_report.txt`).

| PDF scenario | Tests |
|---|---|
| TC01 BR1 | `test_tc01_br1_allowed_uses_factor_of_activity_year`, `test_tc01_br1_rejected_when_no_factor_for_that_year` |
| TC02 BR2 | `test_tc02_br2_allowed_verified_entry_is_reported`, `test_tc02_br2_rejected_unverified_entry_is_not_reported` |
| TC03 BR3 | `test_tc03_br3_allowed_baseline_before_target`, `test_tc03_br3_rejected_baseline_not_before_target` (×2) |
| TC04 BR4 | `test_tc04_br4_allowed_different_person_verifies`, `test_tc04_br4_rejected_same_person_verifies` |
| TC05 core logic | `test_tc05_calculate_co2e` (5 value sets), lifecycle, invalid transitions, return to Draft, recalculation on edit |
| TC06 reports | R1 (all years and one year), R2, R3, saving estimate |
| TC07 not found | 7 unknown-ID lookups + verify an unknown record |
| TC08 validation | 9 invalid inputs at the validator + empty and invalid values at the service |
| Demo A1, A2 | `test_demo_a1_...`, `test_demo_a2_...` |
| Transaction | commit and rollback of initiative + junction rows |
| MongoDB log | insert per operation, no log on failure, find by date range, count per operation |

## 6. Design summary

### Database (SQL Server)

- **8 tables:** `app_user`, `facility`, `activity_type`, `emission_factor`, `activity_record` (main transaction table), `reduction_target`, `initiative`, and the junction table **`initiative_facility`** (many-to-many between initiatives and facilities).
- **Constraints:** PK on every table, FKs for every parent–child link, UNIQUE (`facility_code`, `type_code`, one factor per type per year, target and initiative names), NOT NULL, and CHECKs (status values, quantity > 0, percentages 0–100, `baseline_year < target_year`, `verified_by <> entered_by`).
- **Views:** `vw_verified_emissions` (verified data only) and `vw_target_progress` (R2).
- **Transaction:** creating an initiative inserts into `initiative` **and** `initiative_facility` inside one transaction. If any facility link fails, everything is rolled back. This is in `add_initiative()` in the service and in `sql/04_transaction_demo.sql`.
- ER diagram and 3NF notes: [docs/er_diagram.md](docs/er_diagram.md).

### Business rules

| Rule | Where | Exception |
|---|---|---|
| **BR1** the factor of the activity's year is used | `get_factor_for_year()` called by `log_activity()` / `update_activity_record()` | `EmissionFactorNotFoundException` |
| **BR2** only verified entries appear in reports | every report reads `vw_verified_emissions` / `vw_target_progress`; `get_verified_record()` | `UnverifiedEntryException` |
| **BR3** baseline year < target year | `_validate_target()` (+ CHECK constraint) | `InvalidTargetException` |
| **BR4** the person who entered a record cannot verify it | `verify_activity_record()` (+ CHECK constraint) | `SelfVerificationException` |

### Core logic

- **Lifecycle:** Draft → Submitted → Verified. A VERIFIER can also return a Submitted record to Draft. Only a Draft can be edited or deleted, and a Verified record is final. Any other move raises `InvalidStatusTransitionException`.
- **Calculation:** `CO2e (kg) = quantity × kg CO2e per unit`, in `Decimal`, rounded half-up to 3 decimals.
- **Many-to-many:** initiatives ↔ facilities through `initiative_facility`, which also holds the expected reduction % per facility.

### Exceptions (`exception/`)

The base class is `ESGTrackerException`. The specific exceptions are `RecordNotFoundException`, `EmissionFactorNotFoundException`, `UnverifiedEntryException`, `InvalidTargetException`, `SelfVerificationException`, `InvalidStatusTransitionException`, `UnauthorizedActionException`, `ValidationException`, `DuplicateRecordException`, `RecordInUseException` and `DatabaseConnectionException`. The service raises them, and `MainModule._run_action()` handles each one with a clear message. A final catch-all means the menu never crashes.

### MongoDB activity log

Every successful operation writes one document to `activity_log`:

```json
{ "operation": "VERIFY_ACTIVITY", "entity": "activity_record", "record_id": 35,
  "performed_by": "verifier.meera", "performed_at": "2026-12-13T21:29:40",
  "details": { "entered_by": "verifier.james", "verified_by": "verifier.meera", "co2e_kg": "27800.000" } }
```

Supported operations: insert (`insert_log`), find by record ID, find by date range, and count per operation type (aggregation pipeline `$group` / `$sort`). Menu option 7 shows all of them. The URI and database name come only from `config.ini`.

## 7. Demo scenarios

- **A1:** as `clerk.rahul`, log 10,000 kWh of electricity for BLR-OFF in 2023 and again in 2024. The results are 10,000 × 0.716 = **7,160 kg** and 10,000 × 0.708 = **7,080 kg**.
- **A2:** as `verifier.james`, log and submit an entry, then try to verify it: this is **refused by BR4**. R1 for 2025 has no BLR-OFF Q3 row. Switch to `verifier.meera` and verify: R1 now shows BLR-OFF Q3 = **27,800 kg**.

Full console output of both runs: [docs/demo_A1_A2_transcript.txt](docs/demo_A1_A2_transcript.txt). A run with deliberately invalid input: [docs/invalid_input_transcript.txt](docs/invalid_input_transcript.txt).

## 8. Screenshots

*Add screenshots of these console runs to `docs/screenshots/`: login and main menu, A1, A2, R1–R3, activity log counts, and the test run.* The console transcripts in `docs/` show the same output as text.

## 9. Assumptions

1. **Users and roles:** a user table records who entered and who verified each record (needed for BR4). Anyone logged in can enter data. Only a `VERIFIER` can verify or return entries. There is no password login, because the PDF does not ask for authentication.
2. **Units:** each activity type has one fixed unit (kWh, litre, m3, kg, pkm). Quantities are entered in that unit, so unit conversion is not needed.
3. **Emission factors** are in kg CO2e per unit. The sample values are **illustrative**, shaped like published grid and fuel factors, not an official data set.
4. **The CO2e snapshot:** `co2e_kg` is stored when a record is logged or a Draft is edited. Editing a factor later does not change records already calculated, so verified, reported numbers stay stable. A Draft that is edited is recalculated with the current factor of its year.
5. **Activity dates** cannot be in the future. Quantities allow up to 3 decimals, and budgets up to 2.
6. **Quarters** are calendar quarters (Q1 = Jan–Mar).
7. **R2 progress:** a target's baseline is the verified emissions of its baseline year, for one facility or all facilities (`facility_id` NULL = company-wide). The current year is the latest year after the baseline, up to the target year, that has verified data. To avoid treating a part-year as a reduction, the current year is compared with the **same quarters** of the baseline year. Achieved % = (comparable baseline − current) / comparable baseline. Progress % = achieved % ÷ required %. The status is Achieved, In progress, Off track or No data.
8. **R3 "emission source"** = one facility + one activity type, ranked by total verified CO2e.
9. **Optional extra (saving estimate):** for each facility in an initiative, saving = the facility's verified emissions in the target's baseline year × the expected reduction %. The total and the budget per tonne saved are shown.
10. **MongoDB availability:** the log is written after the SQL work is committed. If MongoDB is down, the SQL change is kept and the menu shows a warning that the log entry was not written.
11. Facilities that have history cannot be deleted (`RecordInUseException`). Mark them inactive instead, and inactive facilities cannot receive new activity data.

## 10. Sprint tracking

| Sprint | Deliverables | Tag |
|---|---|---|
| 1: Database and domain model | ER diagram, SQL scripts (tables, sample data, reports), project skeleton, entity classes | `sprint-1` |
| 2: Data access and business logic | settings file, property reader, connection classes (SQL Server + MongoDB), service ABC + implementation, exceptions, MongoDB log | `sprint-2` |
| 3: Application, testing and delivery | MainModule menu, validation, 51 unit tests, README, demo transcripts | `sprint-3` |

## 11. Use of an AI assistant

This project was built with the help of an AI coding assistant (Claude, by Anthropic), used to draft the schema, the code, the tests and this README. The author has reviewed the code and can explain every part of it.
