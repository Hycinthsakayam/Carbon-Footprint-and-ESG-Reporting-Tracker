# ER diagram: Carbon Footprint and ESG Reporting Tracker

GitHub renders the diagram below directly. To get an image, paste the block into <https://mermaid.live> and export it as PNG or SVG.

```mermaid
erDiagram
    APP_USER ||--o{ ACTIVITY_RECORD : "enters (entered_by)"
    APP_USER |o--o{ ACTIVITY_RECORD : "verifies (verified_by)"
    APP_USER ||--o{ REDUCTION_TARGET : "creates (created_by)"
    FACILITY ||--o{ ACTIVITY_RECORD : "has"
    ACTIVITY_TYPE ||--o{ ACTIVITY_RECORD : "classifies"
    ACTIVITY_TYPE ||--o{ EMISSION_FACTOR : "has one per year"
    EMISSION_FACTOR ||--o{ ACTIVITY_RECORD : "used to calculate"
    FACILITY |o--o{ REDUCTION_TARGET : "scopes (NULL = company-wide)"
    REDUCTION_TARGET ||--o{ INITIATIVE : "is supported by"
    INITIATIVE ||--|{ INITIATIVE_FACILITY : "runs at"
    FACILITY ||--o{ INITIATIVE_FACILITY : "takes part in"

    APP_USER {
        int user_id PK
        varchar user_name UK "NOT NULL"
        varchar full_name "NOT NULL"
        varchar user_role "CHECK clerk / analyst / verifier"
        bit is_active
    }
    FACILITY {
        int facility_id PK
        varchar facility_code UK "NOT NULL"
        varchar facility_name "NOT NULL"
        varchar facility_type "NOT NULL"
        varchar city "NOT NULL"
        varchar country "NOT NULL"
        bit is_active
    }
    ACTIVITY_TYPE {
        int activity_type_id PK
        varchar type_code UK "NOT NULL"
        varchar type_name "NOT NULL"
        varchar unit "NOT NULL"
        tinyint ghg_scope "CHECK 1-3"
    }
    EMISSION_FACTOR {
        int factor_id PK
        int activity_type_id FK "UK with factor_year"
        smallint factor_year "UK with activity_type_id"
        decimal kg_co2e_per_unit "DECIMAL(12,6) > 0"
        varchar source "NOT NULL"
    }
    ACTIVITY_RECORD {
        int record_id PK
        int facility_id FK
        int activity_type_id FK
        date activity_date "NOT NULL"
        decimal quantity "DECIMAL(18,3) > 0"
        int factor_id FK "with activity_type_id"
        decimal co2e_kg "quantity x factor"
        varchar record_status "Draft / Submitted / Verified"
        int entered_by FK
        datetime2 entered_at
        int verified_by FK "NULL, <> entered_by"
        datetime2 verified_at
        varchar notes
    }
    REDUCTION_TARGET {
        int target_id PK
        varchar target_name UK
        int facility_id FK "NULL = company-wide"
        smallint baseline_year "CHECK < target_year"
        smallint target_year
        decimal reduction_pct "DECIMAL(5,2) 0-100"
        int created_by FK
        datetime2 created_at
    }
    INITIATIVE {
        int initiative_id PK
        varchar initiative_name UK
        varchar description
        int target_id FK
        date start_date "NOT NULL"
        date end_date "CHECK >= start_date"
        decimal budget "DECIMAL(18,2) money"
        varchar initiative_status "Planned / InProgress / Completed / Cancelled"
    }
    INITIATIVE_FACILITY {
        int initiative_id PK, FK "ON DELETE CASCADE"
        int facility_id PK, FK
        decimal expected_reduction_pct "DECIMAL(5,2) 0-100"
        date assigned_on
    }
```

## Relationships

| Relationship | Type | Enforced by |
|---|---|---|
| Initiative ↔ Facility | **many-to-many** | junction table `initiative_facility`, composite PK (initiative_id, facility_id) |
| Facility → Activity record | one-to-many | `fk_record_facility` |
| Activity type → Activity record | one-to-many | `fk_record_activity_type` |
| Activity type → Emission factor | one-to-many (one per year) | `fk_factor_activity_type` + UNIQUE (activity_type_id, factor_year) |
| Emission factor → Activity record | one-to-many | composite FK `fk_record_factor` (factor_id, activity_type_id): a record cannot point at another type's factor |
| User → Activity record (entered / verified) | one-to-many (×2) | `fk_record_entered_by`, `fk_record_verified_by` |
| Facility → Reduction target | one-to-many (optional) | `fk_target_facility` (NULL = company-wide) |
| Reduction target → Initiative | one-to-many | `fk_initiative_target` |
| User → Reduction target | one-to-many | `fk_target_created_by` |

## Normalisation (3NF)

- **1NF:** every column holds one atomic value, and every table has a primary key. There are no repeating groups: an initiative's facilities are rows in `initiative_facility`, not a list in a column.
- **2NF:** the only composite key is in `initiative_facility`. Its non-key columns (`expected_reduction_pct`, `assigned_on`) describe the pair, not one half of it.
- **3NF:** facility, activity type, unit, scope and factor details live only in their own tables. Records refer to them by foreign key, so a facility name, unit or factor value is never repeated.
- **Deliberate snapshot:** `activity_record.co2e_kg` (with `factor_id`) stores the result of the calculation at entry time. This is intentional. A verified, reported figure must not change if someone later edits an emission factor. The composite FK keeps the stored factor consistent with the record's activity type. The service recalculates the value whenever a Draft is edited.

## Views

- `vw_verified_emissions`: only `Verified` records joined with facility, type and factor, plus year and quarter. R1 and R3 read from it (BR2).
- `vw_target_progress`: R2 progress per target. It compares the latest year with verified data against the baseline year, using the same quarters in both years.
