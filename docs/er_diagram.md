# ER diagram: Carbon Footprint and ESG Reporting Tracker

GitHub renders the diagram below directly. To get an image, paste the block into <https://mermaid.live> and export it as PNG or SVG.

<img width="1448" height="1086" alt="Carbon Footprint and ESG Reporting ER Diagram" src="https://github.com/user-attachments/assets/1ba627a4-d9de-4369-a45a-76f203e824f2" />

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
