# Carbon Footprint and ESG Reporting Tracker

A console app for recording a company's energy and fuel use, turning it into CO2e emissions, and reporting on reduction targets. It only ever reports figures that have been checked. Built in Python with SQL Server and MongoDB as my final capstone project.

---

## Problem statement

Companies are now expected to report their carbon emissions and show they're actually bringing them down. In practice, the data usually sits in spreadsheets kept by different people at different sites. Units get mixed up, people use last year's emission factors (or ones from a few years back), and nobody can easily say whether a number has been checked or was just typed in.

That causes a few real problems:

- The same amount of electricity can come out as a different CO2e figure depending on which factor someone happened to use.
- Unchecked numbers end up in reports that go to management or regulators.
- It's hard to see whether the company is on track for its targets, or which sites and activities cause most of the emissions.

There are three kinds of people involved: a **data entry clerk** who records the activity data, a **sustainability analyst** who sets targets and plans initiatives, and a **verifier** who checks entries before they count.

## Proposed solution

I built a menu-driven console application that keeps all of this in one database and enforces a few simple rules:

- **One place for the data.** Facilities, activity types (electricity, diesel, gas and so on), emission factors, activity records, targets and initiatives are all stored in SQL Server.
- **The right factor, automatically.** Each activity type has one emission factor per year. When you log an activity, the app picks the factor for the year of that activity and calculates CO2e as quantity × factor. Nobody has to look it up by hand.
- **A checking step.** Every entry starts as a Draft, gets submitted, and only becomes Verified when a verifier approves it. The person who entered a record can't verify it themselves.
- **Reports from verified data only.** The three reports (emissions per facility per quarter, progress against targets, and the five biggest emission sources) ignore anything that hasn't been verified.
- **Targets and initiatives.** Analysts can set reduction targets, create initiatives that run across several facilities, see how each target is going, and get a rough estimate of what an initiative might save.
- **An audit trail.** Every successful action is written to a MongoDB activity log, so you can see who did what and when.

## Features

| Ref | What you can do |
|---|---|
| FR1 | Add, edit, delete and list facilities and activity types |
| FR2 | Keep emission factors by year, and look up the factor for any type and year |
| FR3 | Log activity data and see its CO2e straight away; edit or delete it while it's still a Draft |
| FR4 | Set reduction targets, create initiatives linked to facilities, and track progress |
| FR5 | Submit entries, and verify them or send them back as a verifier |
| R1 | Report: emissions per facility per quarter |
| R2 | Report: progress against each target |
| R3 | Report: the five biggest emission sources |
| Extra | Estimate how much an initiative could save |
| Log | Browse the MongoDB activity log by record ID or date range, with counts per action |

## Tech stack

| Part | What I used |
|---|---|
| Language | Python 3.13 |
| Database | Microsoft SQL Server (Express), with scripts in T-SQL |
| Activity log | MongoDB |
| Database drivers | `pyodbc` with ODBC Driver 18 for SQL Server, and `pymongo` |
| Testing | `pytest` |
| Settings | `config.ini` (connection details live here and nowhere else) |
| Numbers | `decimal.Decimal` for quantities, CO2e and money, never `float` |
| IDE | VS Code |

## ER diagram

GitHub draws this diagram automatically from the code below.

```mermaid
erDiagram
    APP_USER ||--o{ ACTIVITY_RECORD : "enters"
    APP_USER |o--o{ ACTIVITY_RECORD : "verifies"
    APP_USER ||--o{ REDUCTION_TARGET : "creates"
    FACILITY ||--o{ ACTIVITY_RECORD : "has"
    ACTIVITY_TYPE ||--o{ ACTIVITY_RECORD : "classifies"
    ACTIVITY_TYPE ||--o{ EMISSION_FACTOR : "has one per year"
    EMISSION_FACTOR ||--o{ ACTIVITY_RECORD : "used for"
    FACILITY |o--o{ REDUCTION_TARGET : "scopes"
    REDUCTION_TARGET ||--o{ INITIATIVE : "supported by"
    INITIATIVE ||--|{ INITIATIVE_FACILITY : "runs at"
    FACILITY ||--o{ INITIATIVE_FACILITY : "takes part in"

    APP_USER {
        int user_id PK
        varchar user_name UK
        varchar full_name
        varchar user_role
        bit is_active
    }
    FACILITY {
        int facility_id PK
        varchar facility_code UK
        varchar facility_name
        varchar facility_type
        varchar city
        varchar country
        bit is_active
    }
    ACTIVITY_TYPE {
        int activity_type_id PK
        varchar type_code UK
        varchar type_name
        varchar unit
        tinyint ghg_scope
    }
    EMISSION_FACTOR {
        int factor_id PK
        int activity_type_id FK
        smallint factor_year
        decimal kg_co2e_per_unit
        varchar source
    }
    ACTIVITY_RECORD {
        int record_id PK
        int facility_id FK
        int activity_type_id FK
        date activity_date
        decimal quantity
        int factor_id FK
        decimal co2e_kg
        varchar record_status
        int entered_by FK
        datetime2 entered_at
        int verified_by FK
        datetime2 verified_at
        varchar notes
    }
    REDUCTION_TARGET {
        int target_id PK
        varchar target_name UK
        int facility_id FK
        smallint baseline_year
        smallint target_year
        decimal reduction_pct
        int created_by FK
    }
    INITIATIVE {
        int initiative_id PK
        varchar initiative_name UK
        varchar description
        int target_id FK
        date start_date
        date end_date
        decimal budget
        varchar initiative_status
    }
    INITIATIVE_FACILITY {
        int initiative_id PK, FK
        int facility_id PK, FK
        decimal expected_reduction_pct
        date assigned_on
    }
```

### About the database

- There are **8 tables**. `initiative_facility` is the junction table for the many-to-many link between initiatives and facilities: one initiative can run at several sites, and one site can be part of several initiatives.
- The brief lists seven entities. I added `app_user`, because you can't enforce "you can't verify your own record" without knowing who entered and who verified each one.
- Every table has a primary key, and every parent–child link has a foreign key. I used UNIQUE constraints where duplicates would be wrong: facility codes, type codes, and one emission factor per type per year. CHECK constraints cover things like status values, positive quantities, percentages between 0 and 100, the baseline year coming before the target year, and the verifier being different from the person who entered the record.
- The design is in **third normal form**. Facility, type and factor details are each stored once and referred to by ID. The one deliberate exception is that each activity record keeps the CO2e it was calculated with. That way, a verified figure doesn't change if someone edits a factor later on.
- There are two **views**: `vw_verified_emissions` (verified records only, used by R1 and R3) and `vw_target_progress` (used by R2).
- **Transaction:** creating an initiative writes to both `initiative` and `initiative_facility`. If linking any facility fails, the whole thing is rolled back. `sql/04_transaction_demo.sql` shows one transaction committing and one rolling back.

There's a longer write-up of the relationships and normalisation in [docs/er_diagram.md](docs/er_diagram.md).

## Project structure

```
Carbon Footprint and ESG Reporting Tracker/
├── config.ini            connection settings
├── requirements.txt
├── sql/
│   ├── 00_create_database.sql
│   ├── 01_create_tables.sql       tables, constraints and views
│   ├── 02_sample_data.sql         sample data (32 activity records)
│   ├── 03_report_queries.sql      R1, R2 and R3
│   └── 04_transaction_demo.sql    commit and rollback example
├── entity/               one class per table, data only
├── dao/
│   ├── esg_tracker_service.py         service interface (abstract base class)
│   ├── esg_tracker_service_impl.py    the implementation, with all the business rules
│   └── activity_log_dao.py            MongoDB activity log
├── exception/            my custom exceptions
├── util/                 settings reader, database connections, input validation
├── main/main_module.py   the menu (MainModule)
├── tests/                51 pytest tests, plus their own settings file
└── docs/                 ER diagram notes, test report and sample console runs
```

## Installation

You'll need:

- Python 3.13
- SQL Server (Express is fine) and ODBC Driver 18 for SQL Server
- MongoDB running locally on the default port (27017)
- SSMS, or `sqlcmd`, to run the scripts

**1. Clone the repo and install the packages**

```
git clone https://github.com/Hycinthsakayam/Carbon-Footprint-and-ESG-Reporting-Tracker.git
cd Carbon-Footprint-and-ESG-Reporting-Tracker
pip install -r requirements.txt
```

**2. Create the database**

In SSMS, connect to `localhost\SQLEXPRESS` and run these three scripts in order:

1. `sql/00_create_database.sql`
2. `sql/01_create_tables.sql`
3. `sql/02_sample_data.sql`

Or from the command line:

```
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\00_create_database.sql
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\01_create_tables.sql
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\02_sample_data.sql
```

Running 01 and 02 again resets everything back to the sample data.

**3. Check the settings in `config.ini`**

It uses Windows login out of the box (`trusted_connection = yes`). If your SQL Server uses a username and password, set `trusted_connection = no` and fill them in. If you're not using a SQLEXPRESS instance, change `host` and add the `port` (usually 1433). For MongoDB, you only need the URI and a database name.

## Usage

Start the app from the project folder:

```
python -m main.main_module
```

First, choose who you're logged in as. The sample data has five users:

| # | User | Role |
|---|---|---|
| 1 | clerk.anita | Data entry clerk |
| 2 | clerk.rahul | Data entry clerk |
| 3 | analyst.priya | Sustainability analyst |
| 4 | verifier.james | Verifier |
| 5 | verifier.meera | Verifier |

Then you get the main menu:

```
  1. Facilities and activity types        (FR1)
  2. Emission factors by year             (FR2)
  3. Activity data and CO2e               (FR3)
  4. Verification workflow                (FR5)
  5. Reduction targets and initiatives    (FR4)
  6. Reports                              (R1-R3)
  7. Activity log (MongoDB)
  8. Switch user
  0. Exit
```

A typical run goes like this:

1. A clerk logs an activity under option 3. The app shows the factor it used and the CO2e straight away. The record is saved as a Draft.
2. The clerk submits it under option 4.
3. Switch to a verifier (option 8), who verifies it under option 4.
4. The record now shows up in the reports under option 6.

If you type something wrong, like letters where a number should be, a badly formatted date, or an ID that doesn't exist, the app tells you what's wrong and takes you back to the menu. It doesn't crash.

## Business rules

| Rule | What happens if it's broken |
|---|---|
| **BR1:** CO2e uses the emission factor for the year of the activity | `EmissionFactorNotFoundException`: you're told to add that year's factor first, and nothing is saved |
| **BR2:** only verified entries appear in reports | reports only read verified data; asking for an unverified record as reported raises `UnverifiedEntryException` |
| **BR3:** a target's baseline year must be earlier than its target year | `InvalidTargetException` |
| **BR4:** the person who entered a record can't verify it | `SelfVerificationException` |

Other things the app enforces:

- Records move Draft → Submitted → Verified. A verifier can also send a submitted record back to Draft.
- Only a Draft can be edited or deleted, and a verified record is final.
- Only verifiers can verify.

Breaking any of these raises its own exception, which the menu catches and explains.

## MongoDB activity log

Every action that succeeds writes one document to the `activity_log` collection. Each document records the action, the record it was about, who did it, when, and a `details` section. For example:

```json
{
  "operation": "VERIFY_ACTIVITY",
  "entity": "activity_record",
  "record_id": 35,
  "performed_by": "verifier.meera",
  "performed_at": "2026-12-13T21:29:40",
  "details": { "entered_by": "verifier.james", "verified_by": "verifier.meera", "co2e_kg": "27800.000" }
}
```

Under menu option 7 you can see recent entries, search by record ID or date range, and count the entries per action (done with an aggregation pipeline).

## Testing

```
python -m pytest -v
```

There are **51 tests and they all pass**. The latest run is in `docs/test_report.txt`. The tests use their own database (`CarbonESGDB_Test`) and their own MongoDB database, so they never touch your demo data. Before each test, the tables and sample data are rebuilt from the same SQL scripts, so the tests can run in any order.

The tests cover:

- each business rule, with one case that passes and one that's rejected
- the CO2e calculation with several sets of numbers
- the Draft → Submitted → Verified lifecycle
- the expected output of R1, R2 and R3 for the sample data
- not-found errors and invalid input
- the initiative transaction committing and rolling back
- the MongoDB log
- both demo scenarios

## Demo scenarios

**A1: the same quantity in two years gives different results.** As `clerk.rahul`, log 10,000 kWh of electricity for the Bengaluru office, once in 2023 and once in 2024. You get 7,160 kg CO2e for 2023 and 7,080 kg for 2024, because the grid factor went down.

**A2: an entry stays out of reports until someone else verifies it.** As `verifier.james`, log an activity for July 2025 and submit it. When James tries to verify it himself, the app refuses. R1 for 2025 has no Bengaluru Q3 row. Switch to `verifier.meera` and verify it, and R1 now shows Bengaluru Q3 at 27,800 kg.

The full console output for both scenarios is in [docs/demo_A1_A2_transcript.txt](docs/demo_A1_A2_transcript.txt). There's also a run where I typed wrong input on purpose, in [docs/invalid_input_transcript.txt](docs/invalid_input_transcript.txt).

## Screenshots

Screenshots go in `docs/screenshots/`. Until they're added, the console transcripts above show the same output as text.

## Assumptions

- There's no password login, because the brief doesn't ask for one; you just choose a user. Anyone can enter data, but only verifiers can verify.
- Each activity type has one fixed unit (kWh, litres, m³, kg or passenger-km), so the app doesn't convert between units.
- The emission factors in the sample data are realistic, but I made them up. They aren't from an official source.
- A record's CO2e is saved when it's logged, so editing a factor later doesn't change figures that are already verified. A Draft is recalculated whenever it's edited.
- Activity dates can't be in the future.
- Quarters are calendar quarters (Q1 is January to March).
- For R2, I compare the latest year that has verified data against the same quarters of the baseline year. Otherwise half a year of data would look like a 50% drop.
- For R3, an "emission source" means one facility plus one activity type, for example Mumbai Data Centre electricity.
- The saving estimate multiplies each linked facility's verified emissions in the target's baseline year by the reduction percentage expected at that facility.
- You can't delete a facility that already has records, but you can mark it inactive.

## Sprints

| Sprint | What was delivered | Git tag |
|---|---|---|
| 1: Database and domain model | SQL scripts, sample data, ER diagram, entity classes | `sprint-1` |
| 2: Data access and business logic | settings and connection classes, exceptions, the service and its implementation, MongoDB log | `sprint-2` |
| 3: Application, testing and delivery | the menu, input validation, tests, README, demo runs | `sprint-3` |

## Future improvements

- Proper login with passwords and permissions for each role
- Importing activity data from a CSV or utility bill export
- Converting between units (for example MWh to kWh)
- Exporting reports to Excel or PDF

## AI assistance

I used an AI coding assistant (Claude) while building this project, for help with parts of the schema, the code, the tests and this README. I've gone through all of it and can explain how each part works.
