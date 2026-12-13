/* =====================================================================
   Carbon Footprint and ESG Reporting Tracker
   Script 03 - Report queries R1-R3 (T-SQL)
   All reports read only VERIFIED entries (BR2) through dbo.vw_verified_emissions.
   ===================================================================== */
USE CarbonESGDB;
GO

/* ---------- R1: Emissions per facility per quarter ---------- */
SELECT  v.facility_code,
        v.facility_name,
        v.activity_year,
        v.activity_quarter,
        COUNT(*)                                   AS entry_count,
        SUM(v.co2e_kg)                             AS total_co2e_kg,
        CAST(SUM(v.co2e_kg) / 1000 AS DECIMAL(18, 3)) AS total_co2e_tonnes
FROM    dbo.vw_verified_emissions v
GROUP BY v.facility_code, v.facility_name, v.activity_year, v.activity_quarter
ORDER BY v.facility_code, v.activity_year, v.activity_quarter;
GO

/* ---------- R2: Progress against each target ---------- */
SELECT  target_id, target_name, target_scope, baseline_year, target_year, reduction_pct,
        baseline_kg, target_kg, current_year, quarters_compared, comparable_baseline_kg,
        current_kg, achieved_pct, progress_pct, progress_status
FROM    dbo.vw_target_progress
ORDER BY target_id;
GO

/* ---------- R3: Five biggest emission sources (facility + activity type) ---------- */
SELECT TOP (5)
        v.facility_code,
        v.facility_name,
        v.type_code,
        v.type_name,
        v.ghg_scope,
        SUM(v.quantity)  AS total_quantity,
        v.unit,
        SUM(v.co2e_kg)   AS total_co2e_kg,
        CAST(SUM(v.co2e_kg) * 100 / (SELECT SUM(co2e_kg) FROM dbo.vw_verified_emissions) AS DECIMAL(6, 2)) AS share_pct
FROM    dbo.vw_verified_emissions v
GROUP BY v.facility_code, v.facility_name, v.type_code, v.type_name, v.ghg_scope, v.unit
ORDER BY total_co2e_kg DESC, v.facility_code, v.type_code;
GO

/* ---------- Extra: BR2 check - entries that are NOT yet in any report ---------- */
SELECT  r.record_id, f.facility_code, t.type_code, r.activity_date, r.co2e_kg, r.record_status
FROM    dbo.activity_record r
        INNER JOIN dbo.facility f      ON f.facility_id = r.facility_id
        INNER JOIN dbo.activity_type t ON t.activity_type_id = r.activity_type_id
WHERE   r.record_status <> 'Verified'
ORDER BY r.record_id;
GO
