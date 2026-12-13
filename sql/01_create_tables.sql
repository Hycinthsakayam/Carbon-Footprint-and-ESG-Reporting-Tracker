/* =====================================================================
   Carbon Footprint and ESG Reporting Tracker
   Script 01 - Tables, constraints and views (T-SQL)
   Re-runnable: drops the objects first, in dependency order.
   ===================================================================== */
USE CarbonESGDB;
GO

DROP VIEW  IF EXISTS dbo.vw_target_progress;
DROP VIEW  IF EXISTS dbo.vw_verified_emissions;
DROP TABLE IF EXISTS dbo.initiative_facility;
DROP TABLE IF EXISTS dbo.initiative;
DROP TABLE IF EXISTS dbo.reduction_target;
DROP TABLE IF EXISTS dbo.activity_record;
DROP TABLE IF EXISTS dbo.emission_factor;
DROP TABLE IF EXISTS dbo.activity_type;
DROP TABLE IF EXISTS dbo.facility;
DROP TABLE IF EXISTS dbo.app_user;
GO

/* ---------- Master: application users (the actors) ---------- */
CREATE TABLE dbo.app_user (
    user_id     INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_app_user PRIMARY KEY,
    user_name   VARCHAR(30)  NOT NULL CONSTRAINT uq_app_user_name UNIQUE,
    full_name   VARCHAR(100) NOT NULL,
    user_role   VARCHAR(30)  NOT NULL
        CONSTRAINT ck_app_user_role CHECK (user_role IN ('DATA_ENTRY_CLERK', 'SUSTAINABILITY_ANALYST', 'VERIFIER')),
    is_active   BIT NOT NULL CONSTRAINT df_app_user_active DEFAULT (1)
);
GO

/* ---------- Master: facility (FR1) ---------- */
CREATE TABLE dbo.facility (
    facility_id    INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_facility PRIMARY KEY,
    facility_code  VARCHAR(20)  NOT NULL CONSTRAINT uq_facility_code UNIQUE,
    facility_name  VARCHAR(100) NOT NULL,
    facility_type  VARCHAR(50)  NOT NULL,
    city           VARCHAR(60)  NOT NULL,
    country        VARCHAR(60)  NOT NULL,
    is_active      BIT NOT NULL CONSTRAINT df_facility_active DEFAULT (1)
);
GO

/* ---------- Master: activity type (FR1) ---------- */
CREATE TABLE dbo.activity_type (
    activity_type_id INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_activity_type PRIMARY KEY,
    type_code        VARCHAR(20)  NOT NULL CONSTRAINT uq_activity_type_code UNIQUE,
    type_name        VARCHAR(100) NOT NULL,
    unit             VARCHAR(20)  NOT NULL,
    ghg_scope        TINYINT      NOT NULL CONSTRAINT ck_activity_type_scope CHECK (ghg_scope IN (1, 2, 3))
);
GO

/* ---------- Master: emission factor by year (FR2, BR1) ----------
   One factor per activity type per year (UNIQUE). */
CREATE TABLE dbo.emission_factor (
    factor_id         INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_emission_factor PRIMARY KEY,
    activity_type_id  INT NOT NULL
        CONSTRAINT fk_factor_activity_type REFERENCES dbo.activity_type (activity_type_id),
    factor_year       SMALLINT NOT NULL CONSTRAINT ck_factor_year CHECK (factor_year BETWEEN 1990 AND 2100),
    kg_co2e_per_unit  DECIMAL(12, 6) NOT NULL CONSTRAINT ck_factor_value CHECK (kg_co2e_per_unit > 0),
    source            VARCHAR(150) NOT NULL,
    CONSTRAINT uq_factor_type_year UNIQUE (activity_type_id, factor_year),
    /* lets activity_record prove that its factor belongs to its own activity type */
    CONSTRAINT uq_factor_id_type UNIQUE (factor_id, activity_type_id)
);
GO

/* ---------- Transaction: activity record (FR3, FR5, BR2, BR4) ----------
   Lifecycle: Draft -> Submitted -> Verified.
   co2e_kg = quantity x factor, stored as a snapshot of the calculation so that
   verified (reported) figures never change if a factor is edited later. */
CREATE TABLE dbo.activity_record (
    record_id         INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_activity_record PRIMARY KEY,
    facility_id       INT NOT NULL
        CONSTRAINT fk_record_facility REFERENCES dbo.facility (facility_id),
    activity_type_id  INT NOT NULL
        CONSTRAINT fk_record_activity_type REFERENCES dbo.activity_type (activity_type_id),
    activity_date     DATE NOT NULL,
    quantity          DECIMAL(18, 3) NOT NULL CONSTRAINT ck_record_quantity CHECK (quantity > 0),
    factor_id         INT NOT NULL,
    co2e_kg           DECIMAL(18, 3) NOT NULL CONSTRAINT ck_record_co2e CHECK (co2e_kg >= 0),
    record_status     VARCHAR(10) NOT NULL CONSTRAINT df_record_status DEFAULT ('Draft')
        CONSTRAINT ck_record_status CHECK (record_status IN ('Draft', 'Submitted', 'Verified')),
    entered_by        INT NOT NULL
        CONSTRAINT fk_record_entered_by REFERENCES dbo.app_user (user_id),
    entered_at        DATETIME2(0) NOT NULL CONSTRAINT df_record_entered_at DEFAULT (SYSDATETIME()),
    verified_by       INT NULL
        CONSTRAINT fk_record_verified_by REFERENCES dbo.app_user (user_id),
    verified_at       DATETIME2(0) NULL,
    notes             VARCHAR(255) NULL,
    CONSTRAINT fk_record_factor FOREIGN KEY (factor_id, activity_type_id)
        REFERENCES dbo.emission_factor (factor_id, activity_type_id),
    /* BR4 safety net at database level */
    CONSTRAINT ck_record_not_self_verified CHECK (verified_by IS NULL OR verified_by <> entered_by),
    CONSTRAINT ck_record_verified_fields CHECK (
        (record_status = 'Verified'  AND verified_by IS NOT NULL AND verified_at IS NOT NULL) OR
        (record_status <> 'Verified' AND verified_by IS NULL     AND verified_at IS NULL))
);
GO
CREATE INDEX ix_record_status_date ON dbo.activity_record (record_status, activity_date);
CREATE INDEX ix_record_facility    ON dbo.activity_record (facility_id);
GO

/* ---------- Master: reduction target (FR4, BR3) ----------
   facility_id NULL means a company-wide target. */
CREATE TABLE dbo.reduction_target (
    target_id      INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_reduction_target PRIMARY KEY,
    target_name    VARCHAR(100) NOT NULL CONSTRAINT uq_target_name UNIQUE,
    facility_id    INT NULL
        CONSTRAINT fk_target_facility REFERENCES dbo.facility (facility_id),
    baseline_year  SMALLINT NOT NULL,
    target_year    SMALLINT NOT NULL,
    reduction_pct  DECIMAL(5, 2) NOT NULL CONSTRAINT ck_target_pct CHECK (reduction_pct > 0 AND reduction_pct <= 100),
    created_by     INT NOT NULL
        CONSTRAINT fk_target_created_by REFERENCES dbo.app_user (user_id),
    created_at     DATETIME2(0) NOT NULL CONSTRAINT df_target_created_at DEFAULT (SYSDATETIME()),
    /* BR3 safety net at database level */
    CONSTRAINT ck_target_years CHECK (baseline_year < target_year)
);
GO

/* ---------- Master: initiative (FR4) ---------- */
CREATE TABLE dbo.initiative (
    initiative_id    INT IDENTITY(1,1) NOT NULL CONSTRAINT pk_initiative PRIMARY KEY,
    initiative_name  VARCHAR(100) NOT NULL CONSTRAINT uq_initiative_name UNIQUE,
    description      VARCHAR(255) NULL,
    target_id        INT NOT NULL
        CONSTRAINT fk_initiative_target REFERENCES dbo.reduction_target (target_id),
    start_date       DATE NOT NULL,
    end_date         DATE NULL,
    budget           DECIMAL(18, 2) NOT NULL CONSTRAINT ck_initiative_budget CHECK (budget >= 0),
    initiative_status VARCHAR(12) NOT NULL CONSTRAINT df_initiative_status DEFAULT ('Planned')
        CONSTRAINT ck_initiative_status CHECK (initiative_status IN ('Planned', 'InProgress', 'Completed', 'Cancelled')),
    CONSTRAINT ck_initiative_dates CHECK (end_date IS NULL OR end_date >= start_date)
);
GO

/* ---------- Junction: initiative <-> facility (many-to-many) ---------- */
CREATE TABLE dbo.initiative_facility (
    initiative_id           INT NOT NULL
        CONSTRAINT fk_initfac_initiative REFERENCES dbo.initiative (initiative_id) ON DELETE CASCADE,
    facility_id             INT NOT NULL
        CONSTRAINT fk_initfac_facility REFERENCES dbo.facility (facility_id),
    expected_reduction_pct  DECIMAL(5, 2) NOT NULL
        CONSTRAINT ck_initfac_pct CHECK (expected_reduction_pct > 0 AND expected_reduction_pct <= 100),
    assigned_on             DATE NOT NULL CONSTRAINT df_initfac_assigned DEFAULT (CAST(SYSDATETIME() AS DATE)),
    CONSTRAINT pk_initiative_facility PRIMARY KEY (initiative_id, facility_id)
);
GO

/* ---------- View: verified emissions only (BR2) - basis for R1 and R3 ---------- */
CREATE VIEW dbo.vw_verified_emissions
AS
SELECT  r.record_id,
        r.facility_id,
        f.facility_code,
        f.facility_name,
        r.activity_type_id,
        t.type_code,
        t.type_name,
        t.ghg_scope,
        t.unit,
        r.activity_date,
        YEAR(r.activity_date)              AS activity_year,
        DATEPART(QUARTER, r.activity_date) AS activity_quarter,
        r.quantity,
        ef.factor_year,
        ef.kg_co2e_per_unit,
        r.co2e_kg
FROM    dbo.activity_record r
        INNER JOIN dbo.facility        f  ON f.facility_id       = r.facility_id
        INNER JOIN dbo.activity_type   t  ON t.activity_type_id  = r.activity_type_id
        INNER JOIN dbo.emission_factor ef ON ef.factor_id        = r.factor_id
WHERE   r.record_status = 'Verified';
GO

/* ---------- View: progress against each target (R2) ----------
   Only verified data is used (through vw_verified_emissions).
   baseline_kg            = full baseline-year emissions (facility or company-wide)
   target_kg              = baseline_kg reduced by reduction_pct (the annual goal)
   current_year           = latest year with verified data after the baseline (up to the target year)
   quarters_compared      = quarters that have verified data in current_year
   comparable_baseline_kg = baseline-year emissions for those same quarters (like-for-like)
   achieved_pct           = reduction from comparable baseline to current, in %
   progress_pct           = achieved_pct as a share of the required reduction_pct */
CREATE VIEW dbo.vw_target_progress
AS
WITH scoped AS (
    SELECT  t.target_id, v.activity_year, v.activity_quarter, v.co2e_kg
    FROM    dbo.reduction_target t
            INNER JOIN dbo.vw_verified_emissions v
                    ON (t.facility_id IS NULL OR v.facility_id = t.facility_id)
),
latest_year AS (
    SELECT  t.target_id,
            MAX(s.activity_year) AS current_year
    FROM    dbo.reduction_target t
            LEFT JOIN scoped s
                   ON s.target_id = t.target_id
                  AND s.activity_year >  t.baseline_year
                  AND s.activity_year <= t.target_year
    GROUP BY t.target_id
),
current_quarters AS (
    SELECT DISTINCT s.target_id, s.activity_quarter
    FROM    scoped s
            INNER JOIN latest_year ly
                    ON ly.target_id = s.target_id
                   AND s.activity_year = ly.current_year
),
totals AS (
    SELECT  t.target_id,
            ly.current_year,
            (SELECT ISNULL(SUM(s.co2e_kg), 0) FROM scoped s
              WHERE s.target_id = t.target_id AND s.activity_year = t.baseline_year)       AS baseline_kg,
            (SELECT ISNULL(SUM(s.co2e_kg), 0) FROM scoped s
              WHERE s.target_id = t.target_id AND s.activity_year = t.baseline_year
                AND s.activity_quarter IN (SELECT cq.activity_quarter FROM current_quarters cq
                                            WHERE cq.target_id = t.target_id))             AS comparable_baseline_kg,
            (SELECT ISNULL(SUM(s.co2e_kg), 0) FROM scoped s
              WHERE s.target_id = t.target_id AND s.activity_year = ly.current_year)       AS current_kg,
            (SELECT COUNT(*) FROM current_quarters cq WHERE cq.target_id = t.target_id)    AS quarters_compared
    FROM    dbo.reduction_target t
            INNER JOIN latest_year ly ON ly.target_id = t.target_id
)
SELECT  t.target_id,
        t.target_name,
        ISNULL(f.facility_name, 'All facilities')                                   AS target_scope,
        t.baseline_year,
        t.target_year,
        t.reduction_pct,
        x.baseline_kg,
        CAST(x.baseline_kg * (100 - t.reduction_pct) / 100 AS DECIMAL(18, 3))         AS target_kg,
        x.current_year,
        x.quarters_compared,
        CASE WHEN x.current_year IS NULL THEN NULL ELSE x.comparable_baseline_kg END   AS comparable_baseline_kg,
        CASE WHEN x.current_year IS NULL THEN NULL ELSE x.current_kg END               AS current_kg,
        CASE WHEN x.comparable_baseline_kg > 0 AND x.current_year IS NOT NULL
             THEN CAST((x.comparable_baseline_kg - x.current_kg) * 100
                       / x.comparable_baseline_kg AS DECIMAL(9, 2))
        END                                                                           AS achieved_pct,
        CASE WHEN x.comparable_baseline_kg > 0 AND x.current_year IS NOT NULL
             THEN CAST((x.comparable_baseline_kg - x.current_kg) * 100
                       / x.comparable_baseline_kg * 100 / t.reduction_pct AS DECIMAL(9, 2))
        END                                                                           AS progress_pct,
        CASE WHEN x.current_year IS NULL OR x.comparable_baseline_kg = 0 THEN 'No data'
             WHEN (x.comparable_baseline_kg - x.current_kg) * 100
                  / x.comparable_baseline_kg >= t.reduction_pct                       THEN 'Achieved'
             WHEN x.current_kg < x.comparable_baseline_kg                             THEN 'In progress'
             ELSE 'Off track'
        END                                                                           AS progress_status
FROM    dbo.reduction_target t
        LEFT JOIN dbo.facility f ON f.facility_id = t.facility_id
        INNER JOIN totals x      ON x.target_id   = t.target_id;
GO

PRINT 'Tables and views created.';
GO
