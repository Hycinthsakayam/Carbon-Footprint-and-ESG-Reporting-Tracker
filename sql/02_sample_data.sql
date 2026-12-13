/* =====================================================================
   Carbon Footprint and ESG Reporting Tracker
   Script 02 - Sample data (T-SQL)
   Run after 01_create_tables.sql (which recreates empty tables).
   Emission factor values are illustrative (kg CO2e per unit), shaped like
   published grid/fuel factors; they are not an official data set.
   ===================================================================== */
USE CarbonESGDB;
GO
SET NOCOUNT ON;
GO

/* ---------- Users (actors) ---------- */
INSERT INTO dbo.app_user (user_name, full_name, user_role) VALUES
 ('clerk.anita',   'Anita Rao',    'DATA_ENTRY_CLERK'),        -- 1
 ('clerk.rahul',   'Rahul Menon',  'DATA_ENTRY_CLERK'),        -- 2
 ('analyst.priya', 'Priya Nair',   'SUSTAINABILITY_ANALYST'),  -- 3
 ('verifier.james','James Thomas', 'VERIFIER'),                -- 4
 ('verifier.meera','Meera Iyer',   'VERIFIER');                -- 5
GO

/* ---------- Facilities ---------- */
INSERT INTO dbo.facility (facility_code, facility_name, facility_type, city, country) VALUES
 ('CHN-PLT', 'Chennai Manufacturing Plant', 'Manufacturing', 'Chennai',   'India'),  -- 1
 ('PUN-WH',  'Pune Warehouse',              'Warehouse',     'Pune',      'India'),  -- 2
 ('BLR-OFF', 'Bengaluru Tech Office',       'Office',        'Bengaluru', 'India'),  -- 3
 ('MUM-DC',  'Mumbai Data Centre',          'Data Centre',   'Mumbai',    'India'),  -- 4
 ('HYD-LAB', 'Hyderabad R&D Lab',           'Laboratory',    'Hyderabad', 'India');  -- 5
GO

/* ---------- Activity types ---------- */
INSERT INTO dbo.activity_type (type_code, type_name, unit, ghg_scope) VALUES
 ('ELEC',   'Grid electricity',              'kWh',  2),  -- 1
 ('DIESEL', 'Diesel (generators and fleet)', 'litre',1),  -- 2
 ('NATGAS', 'Natural gas',                   'm3',   1),  -- 3
 ('LPG',    'Liquefied petroleum gas',       'kg',   1),  -- 4
 ('AIR',    'Business air travel',           'pkm',  3);  -- 5
GO

/* ---------- Emission factors by year (3 years x 5 types) ---------- */
INSERT INTO dbo.emission_factor (activity_type_id, factor_year, kg_co2e_per_unit, source) VALUES
 (1, 2023, 0.716000, 'National grid average factor 2023 (illustrative)'),
 (1, 2024, 0.708000, 'National grid average factor 2024 (illustrative)'),
 (1, 2025, 0.695000, 'National grid average factor 2025 (illustrative)'),
 (2, 2023, 2.687000, 'Fuel combustion factor - diesel 2023 (illustrative)'),
 (2, 2024, 2.686000, 'Fuel combustion factor - diesel 2024 (illustrative)'),
 (2, 2025, 2.685000, 'Fuel combustion factor - diesel 2025 (illustrative)'),
 (3, 2023, 2.021000, 'Fuel combustion factor - natural gas 2023 (illustrative)'),
 (3, 2024, 2.020000, 'Fuel combustion factor - natural gas 2024 (illustrative)'),
 (3, 2025, 2.019000, 'Fuel combustion factor - natural gas 2025 (illustrative)'),
 (4, 2023, 2.939000, 'Fuel combustion factor - LPG 2023 (illustrative)'),
 (4, 2024, 2.938000, 'Fuel combustion factor - LPG 2024 (illustrative)'),
 (4, 2025, 2.937000, 'Fuel combustion factor - LPG 2025 (illustrative)'),
 (5, 2023, 0.153000, 'Business travel - air, per passenger-km 2023 (illustrative)'),
 (5, 2024, 0.151000, 'Business travel - air, per passenger-km 2024 (illustrative)'),
 (5, 2025, 0.148000, 'Business travel - air, per passenger-km 2025 (illustrative)');
GO

/* ---------- Activity records (32 rows) ----------
   CO2e is calculated here exactly as the application does it (BR1):
   quantity x factor of the activity's own year, rounded to 3 decimals. */
INSERT INTO dbo.activity_record
       (facility_id, activity_type_id, activity_date, quantity, factor_id, co2e_kg,
        record_status, entered_by, entered_at, verified_by, verified_at, notes)
SELECT  s.facility_id, s.activity_type_id, s.activity_date, s.quantity, ef.factor_id,
        CAST(ROUND(s.quantity * ef.kg_co2e_per_unit, 3) AS DECIMAL(18, 3)),
        s.record_status, s.entered_by, DATEADD(DAY, 5, CAST(s.activity_date AS DATETIME2(0))),
        s.verified_by,
        CASE WHEN s.record_status = 'Verified' THEN DATEADD(DAY, 15, CAST(s.activity_date AS DATETIME2(0))) END,
        s.notes
FROM (VALUES
 ( 1, 1, 1, '2023-02-15', 420000.000, 'Verified',  1, 4,    'Q1 utility bill'),
 ( 2, 1, 2, '2023-05-20',  18000.000, 'Verified',  1, 4,    'Generator and forklift diesel'),
 ( 3, 1, 1, '2023-08-14', 410000.000, 'Verified',  1, 4,    'Q3 utility bill'),
 ( 4, 1, 3, '2023-11-10',  25000.000, 'Verified',  1, 5,    'Boiler gas'),
 ( 5, 1, 1, '2024-02-12', 400000.000, 'Verified',  1, 4,    'Q1 utility bill'),
 ( 6, 1, 2, '2024-05-18',  16500.000, 'Verified',  1, 4,    'Generator and forklift diesel'),
 ( 7, 1, 1, '2024-08-16', 390000.000, 'Verified',  1, 5,    'Q3 utility bill'),
 ( 8, 1, 3, '2024-11-12',  23000.000, 'Verified',  1, 5,    'Boiler gas'),
 ( 9, 1, 1, '2025-02-14', 360000.000, 'Verified',  1, 4,    'Q1 utility bill'),
 (10, 1, 2, '2025-05-19',  15000.000, 'Verified',  1, 4,    'Generator and forklift diesel'),
 (11, 1, 1, '2025-08-18', 355000.000, 'Submitted', 1, NULL, 'Q3 utility bill - awaiting verification'),
 (12, 1, 3, '2025-11-11',  21000.000, 'Draft',     1, NULL, 'Boiler gas - meter reading to confirm'),
 (13, 2, 2, '2023-03-10',   6000.000, 'Verified',  1, 5,    'Delivery fleet diesel'),
 (14, 2, 1, '2023-09-12',  80000.000, 'Verified',  1, 5,    'Warehouse lighting and cooling'),
 (15, 2, 2, '2024-03-11',   5600.000, 'Verified',  1, 5,    'Delivery fleet diesel'),
 (16, 2, 1, '2024-09-13',  78000.000, 'Verified',  1, 5,    'Warehouse lighting and cooling'),
 (17, 2, 2, '2025-03-12',   5000.000, 'Draft',     1, NULL, 'Delivery fleet diesel'),
 (18, 3, 1, '2023-06-05',  50000.000, 'Verified',  2, 4,    'Office electricity'),
 (19, 3, 1, '2024-06-05',  50000.000, 'Verified',  2, 4,    'Office electricity - same quantity as 2023'),
 (20, 3, 5, '2024-09-20', 120000.000, 'Verified',  2, 4,    'Client visits - air travel'),
 (21, 3, 1, '2025-06-05',  46000.000, 'Verified',  2, 5,    'Office electricity'),
 (22, 3, 5, '2025-09-22',  90000.000, 'Submitted', 2, NULL, 'Client visits - air travel'),
 (23, 4, 1, '2024-02-20', 950000.000, 'Verified',  2, 5,    'Data hall power H1'),
 (24, 4, 1, '2024-08-21', 980000.000, 'Verified',  4, 5,    'Data hall power H2'),
 (25, 4, 1, '2025-02-19', 900000.000, 'Verified',  2, 4,    'Data hall power H1'),
 (26, 4, 2, '2025-05-22',   4000.000, 'Verified',  2, 4,    'Backup generator tests'),
 (27, 4, 1, '2025-08-20', 920000.000, 'Submitted', 2, NULL, 'Data hall power H2'),
 (28, 5, 4, '2023-12-05',   3000.000, 'Verified',  3, 4,    'Lab burners'),
 (29, 5, 4, '2024-06-10',   2800.000, 'Verified',  3, 4,    'Lab burners'),
 (30, 5, 1, '2024-12-09', 120000.000, 'Verified',  3, 5,    'Lab electricity'),
 (31, 5, 4, '2025-06-11',   2500.000, 'Verified',  3, 4,    'Lab burners'),
 (32, 5, 5, '2025-12-01',  40000.000, 'Draft',     3, NULL, 'Conference travel')
) AS s (seq, facility_id, activity_type_id, activity_date, quantity, record_status, entered_by, verified_by, notes)
INNER JOIN dbo.emission_factor ef
        ON ef.activity_type_id = s.activity_type_id
       AND ef.factor_year      = YEAR(CAST(s.activity_date AS DATE))
ORDER BY s.seq;
GO

/* ---------- Reduction targets ---------- */
INSERT INTO dbo.reduction_target (target_name, facility_id, baseline_year, target_year, reduction_pct, created_by) VALUES
 ('Chennai plant -20% by 2025',        1,    2023, 2025, 20.00, 3),  -- 1
 ('Company-wide -15% by 2026',         NULL, 2024, 2026, 15.00, 3),  -- 2
 ('Mumbai data centre -10% by 2026',   4,    2024, 2026, 10.00, 3),  -- 3
 ('Pune warehouse -25% by 2027',       2,    2023, 2027, 25.00, 3),  -- 4
 ('Bengaluru office -30% by 2028',     3,    2024, 2028, 30.00, 3);  -- 5
GO

/* ---------- Initiatives ---------- */
INSERT INTO dbo.initiative (initiative_name, description, target_id, start_date, end_date, budget, initiative_status) VALUES
 ('Rooftop Solar Phase 1',       '1.2 MW rooftop solar on plant and warehouse roofs', 1, '2024-01-15', '2025-12-31', 4500000.00, 'InProgress'),  -- 1
 ('LED Lighting Retrofit',       'Replace legacy lighting with LED fixtures',         2, '2023-07-01', '2024-03-31',  850000.00, 'Completed'),   -- 2
 ('Data Centre Cooling Upgrade', 'Hot-aisle containment and free cooling',            3, '2025-01-10', NULL,         1200000.00, 'InProgress'),  -- 3
 ('EV Delivery Fleet',           'Replace diesel delivery vans with EVs',             4, '2026-04-01', '2027-03-31', 3000000.00, 'Planned'),     -- 4
 ('Virtual-first Travel Policy', 'Video meetings by default, air travel by approval', 5, '2025-01-01', NULL,          150000.00, 'InProgress');  -- 5
GO

/* ---------- Initiative <-> facility (junction) ---------- */
INSERT INTO dbo.initiative_facility (initiative_id, facility_id, expected_reduction_pct, assigned_on) VALUES
 (1, 1, 12.00, '2024-01-15'),
 (1, 2,  8.00, '2024-01-15'),
 (2, 1,  3.00, '2023-07-01'),
 (2, 3,  5.00, '2023-07-01'),
 (2, 5,  4.00, '2023-07-01'),
 (3, 4,  9.00, '2025-01-10'),
 (4, 2, 15.00, '2026-04-01'),
 (5, 3, 20.00, '2025-01-01'),
 (5, 5, 10.00, '2025-01-01');
GO

PRINT 'Sample data loaded.';
GO
