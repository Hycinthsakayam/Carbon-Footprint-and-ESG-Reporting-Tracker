# Carbon Footprint and ESG Reporting Tracker

This is my final capstone project for the Python track. It's a console app where a company can record things like electricity and fuel use at each of its sites, turn that into CO2e using emission factors, set reduction targets, and report on progress. The relational data lives in SQL Server, and every action is also logged to MongoDB.

The main idea behind the app is that numbers shouldn't show up in reports until they've been checked. A record starts as a Draft, gets submitted, and only counts once a verifier signs it off. The person who typed it in can't be the one who verifies it.

## What I used

- Python 3.13
- SQL Server Express (T-SQL scripts) through `pyodbc` and ODBC Driver 18
- MongoDB through `pymongo`, for the activity log
- `pytest` for the tests
- `decimal.Decimal` for all quantities, CO2e values and money, never `float`

## How the code is organised

I followed the layered structure from the case study:

```
config.ini          connection settings (the only place credentials go)
sql/                database scripts, run in number order
entity/             one class per table, data only
dao/                service interface (ABC), its implementation, and the MongoDB log class
exception/          my custom exceptions
util/               settings reader, SQL Server and MongoDB connections, input validation
main/               MainModule, the menu
tests/              pytest tests and a separate test config
docs/               ER diagram, test report and sample console runs
```

The entity classes only hold data, with private attributes and `@property` getters and setters. All the rules live in `dao/esg_tracker_service_impl.py`.

## Getting it running

You'll need Python 3.13, SQL Server with ODBC Driver 18 (17 works too if you change the driver name in `config.ini`), and MongoDB running locally on the default port.

**1. Install the packages**

```
pip install -r requirements.txt
```

**2. Create the database**

In SSMS, connect to `localhost\SQLEXPRESS` and run these in order:

1. `sql/00_create_database.sql`
2. `sql/01_create_tables.sql`
3. `sql/02_sample_data.sql`

`03_report_queries.sql` has the three report queries if you want to run them by hand, and `04_transaction_demo.sql` shows a transaction committing and then one rolling back.

If you prefer the command line:

```
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\00_create_database.sql
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\01_create_tables.sql
sqlcmd -S "localhost\SQLEXPRESS" -E -C -i sql\02_sample_data.sql
```

Running scripts 01 and 02 again puts the data back to how it started, which is handy before a demo.

**3. Check `config.ini`**

By default it uses Windows login (`trusted_connection = yes`). If your SQL Server uses a username and password, set `trusted_connection = no` and fill those in. If you're on a default instance rather than SQLEXPRESS, change `host` and put the port in (usually 1433). The MongoDB section just needs the URI and a database name, and the collection gets created the first time something is logged.

**4. Start the app**

From the project folder:

```
python -m main.main_module
```

## Using it

When it starts, you pick who you are. The sample data comes with five users:

| # | User | Role |
|---|---|---|
| 1 | clerk.anita | Data entry clerk |
| 2 | clerk.rahul | Data entry clerk |
| 3 | analyst.priya | Sustainability analyst |
| 4 | verifier.james | Verifier |
| 5 | verifier.meera | Verifier |

You can type the number or the name. Option 8 in the main menu lets you switch user, which you'll need to try the verification rules.

The main menu has:

1. **Facilities and activity types**: add, edit, delete and list them (FR1)
2. **Emission factors**: one factor per activity type per year, and you can look up the factor for a given year (FR2)
3. **Activity data**: log an activity and see its CO2e straight away, edit or delete it while it's still a Draft (FR3)
4. **Verification**: submit a Draft, then a verifier can approve it or send it back (FR5)
5. **Targets and initiatives**: set targets, create initiatives and link them to facilities, track progress, and get a rough estimate of what an initiative might save (FR4 and the optional extra)
6. **Reports**: R1 emissions per facility per quarter, R2 progress against each target, R3 the five biggest emission sources
7. **Activity log**: what's been logged in MongoDB, searchable by record ID or date range, with a count per type of action

Whatever you type, the menu shouldn't crash. Bad numbers, dates in the wrong format, IDs that don't exist and rule violations all just give a message and take you back to the menu.

## The business rules and where they're checked

- **BR1, use the factor for the activity's year.** When you log an activity, the app looks up the factor for that activity type in the year of the activity date. If there isn't one, you get an `EmissionFactorNotFoundException` and nothing is saved.
- **BR2, only verified entries in reports.** All three reports read from a view called `vw_verified_emissions`, which only includes verified records. Asking for the reported version of an unverified record raises `UnverifiedEntryException`.
- **BR3, the baseline year must come before the target year.** This is checked when you add or edit a target (`InvalidTargetException`). There's also a CHECK constraint in the database as a backup.
- **BR4, you can't verify your own record.** If the person verifying is the person who entered it, you get a `SelfVerificationException`. This one is also backed up by a CHECK constraint.

CO2e is worked out as quantity × factor and rounded to 3 decimal places.

## Database design

There are eight tables: `app_user`, `facility`, `activity_type`, `emission_factor`, `activity_record`, `reduction_target`, `initiative` and `initiative_facility`. The last one is the junction table, because one initiative can cover several facilities and one facility can be part of several initiatives. I added `app_user` on top of the seven entities in the brief, because BR4 is impossible to enforce without knowing who entered and who verified each record.

The ER diagram, the full list of relationships, and my notes on normalisation are in [docs/er_diagram.md](docs/er_diagram.md).

For the transaction requirement, creating an initiative writes to both `initiative` and `initiative_facility`. If linking any one of the facilities fails, the whole thing is rolled back, so you never end up with an initiative that has only half its facilities.

## MongoDB activity log

Every action that succeeds writes one document to the `activity_log` collection. Each document has the action name, which record it was about, who did it, when, and a `details` section with the specifics. For example, when a record is verified the details include who entered it, who verified it and its CO2e. Menu option 7 lets you look through the log and see how many of each action there have been (that count uses an aggregation pipeline).

If MongoDB happens to be down, the SQL change still goes through and the app warns you that the log entry couldn't be written.

## Tests

```
python -m pytest -v
```

There are 51 tests and they all pass (the last run is saved in `docs/test_report.txt`). They don't touch the main database. They use `tests/test_config.ini`, which points at a separate `CarbonESGDB_Test` database and a separate MongoDB database. Before every test, the tables and sample data are rebuilt from the same scripts in `sql/`, so the tests can run in any order.

They cover:

- each business rule, with one case that passes and one that's rejected
- the CO2e calculation with several sets of numbers, and the Draft → Submitted → Verified lifecycle
- the expected results of R1, R2 and R3 on the sample data
- not-found errors for IDs that don't exist
- bad and empty input
- the initiative transaction committing and rolling back
- the MongoDB log (inserts, searching by date, and the counts)
- the two demo scenarios below

## Demo scenarios

**A1, same quantity in different years.** Log in as `clerk.rahul` and log 10,000 kWh of electricity for the Bengaluru office, once dated in 2023 and once in 2024. You get 7,160 kg for 2023 and 7,080 kg for 2024, because the grid factor dropped between those years.

**A2, entries only show up once someone else verifies them.** Log in as `verifier.james`, log an activity for July 2025 and submit it. If you try to verify it as James, the app refuses. Check R1 for 2025 and there's no Bengaluru Q3 row. Switch to `verifier.meera`, verify it, and run R1 again: Bengaluru Q3 now shows 27,800 kg.

The full console output from both runs is in [docs/demo_A1_A2_transcript.txt](docs/demo_A1_A2_transcript.txt). There's also a run where I deliberately typed wrong things, in [docs/invalid_input_transcript.txt](docs/invalid_input_transcript.txt).

## Screenshots

Screenshots of the app go in `docs/screenshots/`. Until they're added, the transcripts above show the same output as text.

## Assumptions I made

- There's no password login, since the brief doesn't ask for one. You just pick a user. Anyone can log activity data, but only verifiers can verify or send records back.
- Each activity type has one fixed unit (kWh, litres, m³, kg or passenger-km), so the app doesn't convert between units.
- The emission factors in the sample data are made-up but realistic numbers, not an official data set.
- The CO2e for each record is saved when it's logged. If someone edits a factor later, the records already calculated keep their original value, so verified figures don't quietly change. A Draft gets recalculated whenever you edit it.
- Activity dates can't be in the future.
- Quarters are calendar quarters, so Q1 is January to March.
- For R2, I compare the most recent year that has verified data with the same quarters of the baseline year. Comparing half a year against a full year would make it look like emissions halved, so like-for-like seemed fairer.
- For R3, an "emission source" means one facility plus one activity type, for example Mumbai Data Centre electricity.
- The saving estimate takes each linked facility's verified emissions in the target's baseline year and multiplies them by the reduction percentage expected for that facility.
- You can't delete a facility that already has records. You can mark it inactive instead, and then it won't accept new activity data.

## Sprints

I tagged each sprint in Git:

- `sprint-1`: SQL scripts, sample data, ER diagram, entity classes
- `sprint-2`: settings and connection classes, exceptions, the service and its implementation, the MongoDB log
- `sprint-3`: the menu, input validation, tests, this README and the demo runs

## AI assistance

I used an AI coding assistant (Claude) while building this project, for help with parts of the schema, the code, the tests and this README. I've gone through all of it and can explain how each part works.
