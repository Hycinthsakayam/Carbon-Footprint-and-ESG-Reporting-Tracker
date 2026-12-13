/* =====================================================================
   Carbon Footprint and ESG Reporting Tracker
   Script 04 - Multi-table transaction with COMMIT and ROLLBACK (T-SQL)
   Creating an initiative writes to two tables: initiative and the
   initiative_facility junction. Both succeed together or neither does.
   The application does the same thing in ESGTrackerServiceImpl.add_initiative.
   ===================================================================== */
USE CarbonESGDB;
GO
SET NOCOUNT ON;
GO

/* ---------- Case 1: everything valid -> COMMIT ---------- */
BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @new_id INT;

    INSERT INTO dbo.initiative (initiative_name, description, target_id, start_date, budget, initiative_status)
    VALUES ('Heat Pump Pilot', 'Replace gas boiler with heat pump', 1, '2026-01-01', 2200000.00, 'Planned');
    SET @new_id = SCOPE_IDENTITY();

    INSERT INTO dbo.initiative_facility (initiative_id, facility_id, expected_reduction_pct)
    VALUES (@new_id, 1, 6.50),
           (@new_id, 5, 2.00);

    COMMIT TRANSACTION;
    PRINT 'Case 1 committed: initiative ' + CAST(@new_id AS VARCHAR(10)) + ' and 2 facility links saved.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'Case 1 rolled back: ' + ERROR_MESSAGE();
END CATCH;
GO

/* ---------- Case 2: second insert fails (facility 999 does not exist) -> ROLLBACK ---------- */
BEGIN TRY
    BEGIN TRANSACTION;

    DECLARE @bad_id INT;

    INSERT INTO dbo.initiative (initiative_name, description, target_id, start_date, budget, initiative_status)
    VALUES ('Broken Initiative', 'Will be rolled back', 1, '2026-01-01', 1000.00, 'Planned');
    SET @bad_id = SCOPE_IDENTITY();

    INSERT INTO dbo.initiative_facility (initiative_id, facility_id, expected_reduction_pct)
    VALUES (@bad_id, 999, 5.00);   -- foreign key violation

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'Case 2 rolled back: ' + ERROR_MESSAGE();
END CATCH;
GO

/* Proof: 'Heat Pump Pilot' exists, 'Broken Initiative' does not. */
SELECT i.initiative_id, i.initiative_name, COUNT(fi.facility_id) AS linked_facilities
FROM   dbo.initiative i
       LEFT JOIN dbo.initiative_facility fi ON fi.initiative_id = i.initiative_id
WHERE  i.initiative_name IN ('Heat Pump Pilot', 'Broken Initiative')
GROUP BY i.initiative_id, i.initiative_name;
GO

/* Clean-up so the sample data stays as delivered (remove this block to keep the demo row).
   initiative_facility rows go too, through ON DELETE CASCADE. */
DELETE FROM dbo.initiative WHERE initiative_name = 'Heat Pump Pilot';
GO
